"""Marian route resolution for live translation (design 4.9).

Pure and testable: the per-language pivot table, the route resolver and the
cache check. The concrete per-engine translators (Marian/Ollama/Google/DeepL)
need the real engines and land with the live session; only the routing data and
logic live here.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from videotranslator.platforms import loopback_ipv4
from videotranslator.segments import (
    join_sentences, restore_italian_accents, translation_units,
)
from videotranslator.translation import _marian_normalize_lang

# Per-sentence hard timeouts (design 4.9).
TIMEOUTS_S: dict[str, float] = {
    "marian": 5.0,
    "ollama_delayed": 8.0,
    # 3 s left long sentences untranslated with a 32B model (measured 3.0+ s).
    "ollama_live": 5.0,
    "google": 5.0,
    "deepl": 5.0,
}


# A model above this many billion parameters is treated as too heavy for the
# live path (measured on an RTX 3090: qwen3:8b loads in ~22 s and translates a
# sentence in 0.1-0.6 s, qwen3:32b takes ~96 s to load and misses the 5 s
# per-sentence timeout, so every subtitle stays in the source language).
LIVE_HEAVY_PARAMS_B = 9.0

# The parameter size in an Ollama tag: a number directly before a "b"/"B" that
# is not part of a longer token on either side (so "qwen3:32b" -> 32,
# "llama3.1:8b" -> 8, while a version like "qwen2.5" or "8bit" is not mistaken
# for a size). The number must also start its token (not preceded by a letter,
# digit or dot): a mixture-of-experts tag adds the parameters active per token
# as "a<N>b" after the total ("qwen3:30b-a3b" is 30B in all, 3B active;
# "qwen3:235b-a22b"), and the whole model is still loaded, so that suffix, the
# tail "2b" of its "22b" or the "7b" after the dot of a decimal "a2.7b", is
# never read as the size.
_MODEL_PARAMS_RE = re.compile(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*b(?![a-z0-9.])",
                              re.IGNORECASE)
# Mixture-of-experts tag "NxMb" (e.g. "mixtral:8x7b", "8x22b"): the load cost is
# the total N*M billion parameters (8x7b -> 56, 8x22b -> 176), not the M of one
# expert, so this form is resolved before the plain size above.
_MODEL_MOE_RE = re.compile(r"(\d+)\s*x\s*(\d+(?:\.\d+)?)\s*b(?![a-z0-9.])",
                           re.IGNORECASE)
# The active-parameter suffix "a<N>b" of a mixture-of-experts tag, on its own
# ("Hunyuan-A13B" is 80B in all, 13B active). It is not the size, so
# estimate_model_params_b never reads it, but the active count is a true lower
# bound on the total: is_model_heavy_for_live uses it when no total is exposed.
_MODEL_ACTIVE_RE = re.compile(r"(?<![a-z0-9.])a(\d+(?:\.\d+)?)\s*b(?![a-z0-9.])",
                              re.IGNORECASE)


def estimate_model_params_b(model_name: str | None) -> float | None:
    """Estimate an Ollama model's size in billions of parameters from its name.

    Pure and side-effect free. A mixture-of-experts tag ("mixtral:8x7b" -> 56.0)
    counts the total experts; otherwise the number attached to the size "b"
    ("qwen3:32b" -> 32.0, "qwen2.5:14b" -> 14.0, "llama3.1:8b" -> 8.0). The
    active-parameter suffix of a mixture-of-experts tag is not the size
    ("qwen3:30b-a3b" -> 30.0, not 3.0): the whole model still has to load.
    Returns ``None`` when the name does not expose a size, so the caller never
    warns on a guess.
    """
    name = model_name or ""
    moe = _MODEL_MOE_RE.findall(name)
    if moe:
        experts, per_expert = moe[-1]
        try:
            return float(experts) * float(per_expert)
        except ValueError:
            return None
    matches = _MODEL_PARAMS_RE.findall(name)
    if not matches:
        return None
    try:
        return float(matches[-1])
    except ValueError:
        return None


def is_model_heavy_for_live(model_name: str | None, *,
                            threshold_b: float = LIVE_HEAVY_PARAMS_B) -> bool:
    """Whether ``model_name`` is likely too heavy for real-time translation.

    True only when the estimated size is strictly above ``threshold_b`` (so 8b
    passes, 14b/27b/30b/32b/70b do not); an unknown size never counts as heavy,
    unless a mixture-of-experts active-parameter count alone ("a<N>b", e.g.
    "Hunyuan-A13B") already exceeds the threshold, which proves the whole model
    (larger still) is heavy.
    """
    params = estimate_model_params_b(model_name)
    if params is not None:
        return params > threshold_b
    # No total size in the name. A mixture-of-experts active-parameter suffix is
    # a lower bound: when the active parameters alone clear the threshold the
    # total, always larger, does too. Below the threshold the total is unknown,
    # so it still never warns on a guess.
    active = _MODEL_ACTIVE_RE.findall(model_name or "")
    if active:
        try:
            return float(active[-1]) > threshold_b
        except ValueError:
            return False
    return False


@dataclass(frozen=True)
class MarianLeg:
    model: str
    # For target-group models only: the first candidate present in the
    # tokenizer's supported codes wins (chosen at prepare()).
    target_token_candidates: tuple[str, ...] = ()


@dataclass(frozen=True)
class MarianRoute:
    legs: tuple[MarianLeg, ...]  # 1 leg (direct) or 2 legs (pivot through English)
    pivot: bool


def _leg(model: str, *tokens: str) -> MarianLeg:
    return MarianLeg(f"Helsinki-NLP/{model}", tuple(tokens))


# Languages whose X<->en pair is the plain opus-mt-X-en / opus-mt-en-X.
_SIMPLE = ("ar", "cs", "da", "de", "es", "fi", "fr", "hi", "hu", "id", "it",
           "nl", "ru", "sv", "uk", "vi")

# (X -> en leg, en -> X leg) per Marian-normalized code (design 4.9, [FD] Hub
# query 2026-09-25). Norwegian is keyed "nb" (the normalizer maps "no" -> "nb").
EN_LEGS: Mapping[str, tuple[MarianLeg | None, MarianLeg | None]] = {
    **{c: (_leg(f"opus-mt-{c}-en"), _leg(f"opus-mt-en-{c}")) for c in _SIMPLE},
    "zh": (_leg("opus-mt-zh-en"), _leg("opus-mt-en-zh")),
    "el": (_leg("opus-mt-tc-big-el-en"), _leg("opus-mt-en-el")),
    "ja": (_leg("opus-mt-ja-en"), _leg("opus-tatoeba-en-ja")),
    "ko": (_leg("opus-mt-ko-en"), _leg("opus-mt-tc-big-en-ko")),
    "tr": (_leg("opus-mt-tr-en"), _leg("opus-mt-tc-big-en-tr")),
    "pt": (_leg("opus-mt-ROMANCE-en"), _leg("opus-mt-tc-big-en-pt")),
    "ro": (_leg("opus-mt-ROMANCE-en"), _leg("opus-mt-en-ro")),
    "pl": (_leg("opus-mt-pl-en"), _leg("opus-mt-en-zlw", ">>pol<<", ">>pl<<")),
    "nb": (_leg("opus-mt-gmq-en"), _leg("opus-mt-tc-big-en-gmq", ">>nob<<", ">>no<<")),
}


def _available(model: str, hub_has: Callable[[str], bool] | None,
               is_cached: Callable[[str], bool]) -> bool:
    if is_cached(model):
        return True
    return hub_has is not None and hub_has(model)


def marian_route(src: str, tgt: str, *, hub_has: Callable[[str], bool] | None,
                 is_cached: Callable[[str], bool]) -> MarianRoute | None:
    """Resolve a Marian route (design 4.9).

    Order: cached direct ``opus-mt-{s}-{t}``; cached ``tc-big``; the same two on
    the Hub when online (``hub_has`` is None offline, so only cached models
    count); else a pivot ``src -> en -> tgt`` from :data:`EN_LEGS` with each leg
    cached or on the Hub; else ``None`` (the caller shows ``live_err_marian_pair``).
    """
    s = _marian_normalize_lang(src)
    t = _marian_normalize_lang(tgt)
    if s == t:
        return None
    if s == "en" or t == "en":
        code = t if s == "en" else s
        legs = EN_LEGS.get(code)
        if not legs:
            return None
        leg = legs[1] if s == "en" else legs[0]
        if leg is not None and _available(leg.model, hub_has, is_cached):
            return MarianRoute((leg,), False)
        return None
    direct = f"Helsinki-NLP/opus-mt-{s}-{t}"
    tc_big = f"Helsinki-NLP/opus-mt-tc-big-{s}-{t}"
    if is_cached(direct):
        return MarianRoute((MarianLeg(direct),), False)
    if is_cached(tc_big):
        return MarianRoute((MarianLeg(tc_big),), False)
    if hub_has is not None:
        if hub_has(direct):
            return MarianRoute((MarianLeg(direct),), False)
        if hub_has(tc_big):
            return MarianRoute((MarianLeg(tc_big),), False)
    leg_in = EN_LEGS.get(s, (None, None))[0]
    leg_out = EN_LEGS.get(t, (None, None))[1]
    if (leg_in is not None and leg_out is not None
            and _available(leg_in.model, hub_has, is_cached)
            and _available(leg_out.model, hub_has, is_cached)):
        return MarianRoute((leg_in, leg_out), True)
    return None


def _default_is_cached(model: str) -> bool:
    """True when the model is already in the local Hugging Face cache."""
    try:
        from transformers import MarianMTModel  # heavy; imported lazily
        MarianMTModel.from_pretrained(model, local_files_only=True)
        return True
    except Exception:
        return False


def marian_is_cached(route: MarianRoute, *,
                     loader: Callable[[str], bool] | None = None) -> bool:
    """True when every leg of the route is already cached locally."""
    check = loader if loader is not None else _default_is_cached
    return all(check(leg.model) for leg in route.legs)


_HUB_SEEN: dict[str, bool] = {}


def default_hub_has(model: str) -> bool:
    """Best-effort: True when ``model`` exists on the Hugging Face Hub.

    Used by :func:`marian_route` when online so an uncached leg can still be
    selected (and downloaded at prepare). One network call per model, memoized;
    any failure (offline, 404, no ``huggingface_hub``) counts as absent, so the
    resolver falls back to cached-only routing.
    """
    hit = _HUB_SEEN.get(model)
    if hit is not None:
        return hit
    try:
        from huggingface_hub import HfApi
        HfApi().model_info(model)
        ok = True
    except Exception:
        ok = False
    _HUB_SEEN[model] = ok
    return ok


# --- Concrete per-sentence translators (design 4.9). ------------------------

import concurrent.futures
from dataclasses import dataclass as _dataclass


@_dataclass(frozen=True)
class Outcome:
    text: str
    ok: bool
    latency_s: float
    error: str | None = None   # rate_limited | quota | timeout | unavailable | error


class LiveTranslateError(Exception):
    def __init__(self, key: str, params: dict | None = None) -> None:
        super().__init__(key)
        self.key = key
        self.params = params or {}


def _cuda_device(torch_module) -> str:
    try:
        return "cuda" if torch_module.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


class MarianLiveTranslator:
    """Offline MarianMT translator, one tokenizer+model per route leg (design 4.9).

    Loads the leg(s) once on prepare (CUDA if available), runs greedy decoding
    with max_length 512, and for a pivot route runs leg 1 then leg 2 inside the
    same per-sentence timeout. Group target models get their ``>>xxx<<`` token.
    """

    name = "marian"
    online = False

    def __init__(self, *, hub_has=None, is_cached=None, tokenizer_loader=None,
                 model_loader=None, torch_module=None,
                 clock: Callable[[], float] | None = None) -> None:
        self._hub_has = hub_has
        self._is_cached = is_cached if is_cached is not None else (lambda m: True)
        self._tokenizer_loader = tokenizer_loader
        self._model_loader = model_loader
        self._torch = torch_module
        import time as _t
        self._clock = clock or _t.monotonic
        self._legs: list[tuple[Any, Any, str | None]] = []  # (tokenizer, model, token)
        self._pivot = False
        self._langs = ("", "")
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)

    def _load(self):
        if self._tokenizer_loader and self._model_loader:
            return self._tokenizer_loader, self._model_loader, "cpu"
        from transformers import MarianMTModel, MarianTokenizer
        if self._torch is None:
            import torch as torch_module
        else:
            torch_module = self._torch
        device = _cuda_device(torch_module)

        def tok_loader(model):
            return MarianTokenizer.from_pretrained(model)

        def mdl_loader(model):
            return MarianMTModel.from_pretrained(model).to(device)

        return tok_loader, mdl_loader, device

    def prepare(self, src: str, tgt: str) -> None:
        route = marian_route(src, tgt, hub_has=self._hub_has, is_cached=self._is_cached)
        if route is None:
            raise LiveTranslateError("marian_pair", {"src": src, "tgt": tgt})
        self._pivot = route.pivot
        self._langs = (src, tgt)
        tok_loader, mdl_loader, device = self._load()
        self._device = device
        self._legs = []
        for leg in route.legs:
            tokenizer = tok_loader(leg.model)
            model = mdl_loader(leg.model)
            token = self._pick_token(tokenizer, leg.target_token_candidates)
            self._legs.append((tokenizer, model, token))

    @staticmethod
    def _pick_token(tokenizer, candidates: tuple[str, ...]) -> str | None:
        if not candidates:
            return None
        supported = set(getattr(tokenizer, "supported_language_codes", []) or [])
        for candidate in candidates:
            if candidate in supported:
                return candidate
        return candidates[0]

    def _run_leg(self, tokenizer, model, token: str | None, text: str) -> str:
        source = f"{token} {text}" if token else text
        batch = tokenizer([source], return_tensors="pt", truncation=True, max_length=512)
        batch = {k: v.to(getattr(self, "_device", "cpu")) for k, v in batch.items()}
        generated = model.generate(**batch, num_beams=1, max_length=512)
        return tokenizer.batch_decode(generated, skip_special_tokens=True)[0].strip()

    def _translate_sync(self, text: str) -> str:
        # Short sentences can reach us joined ("Yes. I know."), and the models
        # drop content when one input holds several: one at a time.
        src, tgt = self._langs
        done = []
        for current in translation_units(text, src):
            for tokenizer, model, token in self._legs:
                current = self._run_leg(tokenizer, model, token, current)
            done.append(current)
        joined = join_sentences(done, tgt)
        return restore_italian_accents(joined) if _marian_normalize_lang(tgt) == "it" else joined

    def translate(self, text: str, *, context=(), timeout_s: float = 5.0) -> Outcome:
        start = self._clock()
        try:
            future = self._executor.submit(self._translate_sync, text)
            result = future.result(timeout=timeout_s)
            return Outcome(result, True, self._clock() - start)
        except concurrent.futures.TimeoutError:
            return Outcome(text, False, self._clock() - start, error="timeout")
        except Exception:
            return Outcome(text, False, self._clock() - start, error="error")

    def close(self) -> None:
        self._legs = []
        self._executor.shutdown(wait=False)
        if self._torch is not None:
            try:
                self._torch.cuda.empty_cache()
            except Exception:
                pass


def _classify_online_error(exc: Exception) -> str:
    """Map a translator client exception to an Outcome error kind.

    Timeouts and refused connections come first and rate limits match whole
    words: the Ollama URL ends in /api/generate, and a bare "rate" turned a
    connect timeout on a swapping PC into "rate_limited".
    """
    text = f"{type(exc).__name__} {exc}".lower()
    if "timeout" in text or "timed out" in text:
        return "timeout"
    if ("connectionerror" in text or "failed to establish" in text
            or "connection refused" in text or "connection aborted" in text):
        return "unavailable"
    if ("toomanyrequests" in text or "too many requests" in text
            or re.search(r"\b429\b|\brate[ _-]?limit", text)):
        return "rate_limited"
    if "quota" in text or re.search(r"\b456\b", text):
        return "quota"
    return "error"


class GoogleLiveTranslator:
    """Per-sentence Google translation via deep_translator (design 4.9).

    Runs each call in a single-slot executor with ``future.result(timeout)`` so a
    hung request is abandoned instead of blocking the MT thread, and paces calls
    0.3 s apart to stay under the free endpoint's rate limit. Never raises from
    :meth:`translate`; a failure returns the original text with an error kind.
    """

    name = "google"
    online = True
    _PACE_S = 0.3

    def __init__(self, *, translator_factory=None,
                 clock: Callable[[], float] | None = None, sleep=None) -> None:
        self._factory = translator_factory
        import time as _t
        self._clock = clock or _t.monotonic
        self._sleep = sleep or _t.sleep
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        self._translator = None
        self._last_call = 0.0

    def prepare(self, src: str, tgt: str) -> None:
        source = "auto" if not src or src == "auto" else src
        if self._factory is not None:
            self._translator = self._factory(source, tgt)
            return
        from deep_translator import GoogleTranslator
        self._translator = GoogleTranslator(source=source, target=tgt)

    def translate(self, text: str, *, context=(), timeout_s: float = 5.0) -> Outcome:
        start = self._clock()
        wait = self._PACE_S - (start - self._last_call)
        if wait > 0:
            self._sleep(wait)
        self._last_call = self._clock()
        try:
            future = self._executor.submit(self._translator.translate, text)
            result = future.result(timeout=timeout_s)
            return Outcome(result or text, bool(result), self._clock() - start)
        except concurrent.futures.TimeoutError:
            return Outcome(text, False, self._clock() - start, error="timeout")
        except Exception as exc:            # noqa: BLE001 - never raises to the caller
            return Outcome(text, False, self._clock() - start,
                           error=_classify_online_error(exc))

    def close(self) -> None:
        self._executor.shutdown(wait=False)


def _deepl_target(tgt: str) -> str:
    code = tgt.upper()
    return "EN-US" if code == "EN" else code


class DeeplLiveTranslator:
    """Per-sentence DeepL translation over the v2 endpoint (design 4.9).

    Maps the documented statuses to Outcome error kinds: 429 rate_limited, 456
    quota, 403 unavailable, anything else error. Uses a short connect/read
    timeout so a slow response never stalls the MT thread. Never raises.
    """

    name = "deepl"
    online = True

    def __init__(self, *, deepl_key: str = "", post=None,
                 clock: Callable[[], float] | None = None) -> None:
        self._key = (deepl_key or "").strip()
        self._post = post
        import time as _t
        self._clock = clock or _t.monotonic
        self._src: str | None = None
        self._tgt = ""

    def prepare(self, src: str, tgt: str) -> None:
        if not self._key:
            raise LiveTranslateError("deepl_key", {})
        self._src = None if not src or src == "auto" else src.upper()
        self._tgt = _deepl_target(tgt)

    def _endpoint(self) -> str:
        return ("https://api-free.deepl.com/v2/translate" if self._key.endswith(":fx")
                else "https://api.deepl.com/v2/translate")

    def translate(self, text: str, *, context=(), timeout_s: float = 5.0) -> Outcome:
        start = self._clock()
        payload = [("target_lang", self._tgt), ("text", text)]
        if self._src:
            payload.append(("source_lang", self._src))
        headers = {"Authorization": f"DeepL-Auth-Key {self._key}"}
        try:
            if self._post is not None:
                resp = self._post(self._endpoint(), data=payload, headers=headers,
                                  timeout=(3, 5))
            else:
                import requests
                resp = requests.post(self._endpoint(), data=payload, headers=headers,
                                     timeout=(3, 5))
            status = resp.status_code
            if status == 429:
                return Outcome(text, False, self._clock() - start, error="rate_limited")
            if status == 456:
                return Outcome(text, False, self._clock() - start, error="quota")
            if status == 403:
                return Outcome(text, False, self._clock() - start, error="unavailable")
            if status != 200:
                return Outcome(text, False, self._clock() - start, error="error")
            out = (resp.json()["translations"][0]["text"] or "").strip()
            return Outcome(out or text, bool(out), self._clock() - start)
        except Exception:                   # noqa: BLE001 - never raises to the caller
            return Outcome(text, False, self._clock() - start, error="error")

    def close(self) -> None:
        pass


# One sentence at a time needs a tiny context. Ollama's default window (up to
# 32k tokens) makes a 32B model take 29 GB instead of 21, spill onto the CPU
# and answer in 5-6 s, over the 3 s a live sentence has (measured on an RTX
# 3090 next to Whisper large-v3: 1.7 s with this window).
LIVE_OLLAMA_NUM_CTX = 2048
# Loading a large model the first time can take 30-40 s: the warm-up waits
# for it (the session holds the video until the translator is ready) instead
# of letting the first sentences time out.
LIVE_OLLAMA_WARMUP_S = 120.0


class OllamaLiveTranslator:
    """Per-sentence translation through a local Ollama daemon (design 4.9).

    Resolves and health-checks the model once at prepare (raising ``ollama`` when
    the daemon is unreachable or has no model), warms it up with keep_alive
    "30m", and translates one sentence per call with thinking disabled. On close
    it releases the model (keep_alive 0). Never raises from :meth:`translate`.
    """

    name = "ollama"
    online = True

    def __init__(self, *, api_url: str = "http://localhost:11434",
                 model: str = "qwen3:8b", sync_mode: str = "delayed",
                 generate=None, health_check=None,
                 clock: Callable[[], float] | None = None) -> None:
        self._api_url = loopback_ipv4(api_url)
        self._model_req = model or "qwen3:8b"
        self._sync_mode = sync_mode
        self._generate = generate          # (prompt, *, num_predict, timeout) -> str
        self._health = health_check
        import time as _t
        self._clock = clock or _t.monotonic
        self._model = self._model_req
        self._src_name = ""
        self._tgt_name = ""
        self._is_qwen3 = False
        self._thinking_only = False
        self._langs = ("auto", "")
        self._warmup_s: float | None = None

    def prepare(self, src: str, tgt: str) -> None:
        if self._health is not None:
            ok, _msg, resolved = self._health(self._api_url, self._model_req)
        else:
            from .ollama_runtime import _ollama_health_check
            ok, _msg, resolved = _ollama_health_check(self._api_url, self._model_req)
        if not ok:
            raise LiveTranslateError("ollama", {})
        self._model = resolved or self._model_req
        self._is_qwen3 = "qwen3" in self._model.lower()
        from .ollama_runtime import _ollama_lang_name, _ollama_thinking_only
        self._langs = (src, tgt)
        self._src_name = _ollama_lang_name(src)
        self._tgt_name = _ollama_lang_name(tgt)
        if self._generate is None:          # warm the model up (best effort)
            self._thinking_only = _ollama_thinking_only(self._api_url, self._model)
            start = self._clock()
            try:
                self._http_generate(".", num_predict=1,
                                    timeout=(3.05, LIVE_OLLAMA_WARMUP_S),
                                    keep_alive="30m")
            except Exception:               # noqa: BLE001
                pass
            self._warmup_s = self._clock() - start

    def describe(self, ps: dict | None = None) -> str:
        """One line for the log: load time and where the model runs.

        A model partly on the CPU (too big for the free VRAM) is the usual
        reason for sentences that miss their time, so say it plainly.
        """
        parts = [f"Ollama {self._model}"]
        if self._warmup_s is not None:
            parts.append(f"loaded in {self._warmup_s:.1f} s")
        if self._thinking_only:
            parts.append("always reasons before it answers: too slow for live, pick qwen3:4b-instruct")
        try:
            if ps is None:
                import requests
                resp = requests.get(f"{self._api_url}/api/ps", timeout=(3.05, 5.0))
                ps = resp.json()
            entry = next((m for m in ps.get("models") or []
                          if m.get("name") == self._model or m.get("model") == self._model),
                         None)
            if entry and entry.get("size"):
                size, vram = float(entry["size"]), float(entry.get("size_vram") or 0)
                gpu = round(100 * vram / size)
                parts.append(f"{size / 1e9:.1f} GB, {gpu}% GPU / {100 - gpu}% CPU")
                if entry.get("context_length"):
                    parts.append(f"context {entry['context_length']}")
                if gpu < 100:
                    parts.append("part of the model runs on the CPU: slower sentences")
        except Exception:                   # noqa: BLE001 - the line is informative only
            pass
        return ", ".join(parts)

    def translate(self, text: str, *, context=(), timeout_s: float = 8.0) -> Outcome:
        from .ollama_guard import REASONING, translation_problem
        from .ollama_prompt import build_translation_prompt
        from .ollama_runtime import _ollama_strip_preamble
        start = self._clock()
        prompt = build_translation_prompt(
            text, 0.0, self._src_name, self._tgt_name, slot_aware=False,
            is_qwen3=self._is_qwen3, thinking=self._thinking_only, prev_text=None,
            next_text=None, global_context=None)
        try:
            if self._generate is not None:
                raw = self._generate(prompt, num_predict=256, timeout=timeout_s)
            else:
                raw = self._http_generate(prompt, num_predict=1536 if self._thinking_only else 256,
                                          timeout=(3.05, timeout_s), keep_alive="30m")
            out = _ollama_strip_preamble((raw or "").strip())
            if not out and self._thinking_only:
                # Still reasoning when the budget ran out: too slow, not broken.
                return Outcome(text, False, self._clock() - start, error="timeout")
            # An untranslated line is shown as it is: three errors in a row would
            # pause the translation, and a guest may already speak the target language.
            if not out or translation_problem(out, text, *self._langs) == REASONING:
                return Outcome(text, False, self._clock() - start, error="error")
            return Outcome(out, True, self._clock() - start)
        except Exception as exc:            # noqa: BLE001 - never raises to the caller
            return Outcome(text, False, self._clock() - start,
                           error=_classify_online_error(exc))

    def _http_generate(self, prompt: str, *, num_predict: int, timeout, keep_alive):
        import requests
        payload = {"model": self._model, "prompt": prompt, "stream": False,
                   "think": self._thinking_only, "keep_alive": keep_alive,
                   "options": {"temperature": 0, "num_predict": num_predict,
                               "num_ctx": LIVE_OLLAMA_NUM_CTX}}
        resp = requests.post(f"{self._api_url}/api/generate", json=payload,
                             timeout=timeout)
        resp.raise_for_status()
        return resp.json().get("response", "")

    def close(self) -> None:
        if self._generate is None:
            try:
                self._http_generate("", num_predict=1, timeout=(3.05, 5.0),
                                    keep_alive=0)
            except Exception:               # noqa: BLE001
                pass


def make_translator(engine: str, **deps) -> Any:
    """Build the per-sentence translator for ``engine`` (design 4.9).

    MarianMT is fully offline; Google, DeepL and a local Ollama daemon are the
    remaining engines. Unknown engines raise ``internal``.
    """
    if engine == "marian":
        return MarianLiveTranslator(**{k: deps[k] for k in (
            "hub_has", "is_cached", "tokenizer_loader", "model_loader",
            "torch_module", "clock") if k in deps})
    if engine == "google":
        return GoogleLiveTranslator(**{k: deps[k] for k in (
            "translator_factory", "clock", "sleep") if k in deps})
    if engine == "deepl":
        return DeeplLiveTranslator(**{k: deps[k] for k in (
            "deepl_key", "post", "clock") if k in deps})
    if engine == "ollama":
        return OllamaLiveTranslator(**{k: deps[k] for k in (
            "api_url", "model", "sync_mode", "generate", "health_check",
            "clock") if k in deps})
    raise LiveTranslateError("internal", {"engine": engine})
