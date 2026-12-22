import os
import time
import unittest

from videotranslator.live_translate import (
    EN_LEGS,
    LIVE_HEAVY_PARAMS_B,
    TIMEOUTS_S,
    DeeplLiveTranslator,
    GoogleLiveTranslator,
    LiveTranslateError,
    OllamaLiveTranslator,
    MarianLeg,
    MarianLiveTranslator,
    MarianRoute,
    Outcome,
    estimate_model_params_b,
    is_model_heavy_for_live,
    make_translator,
    marian_is_cached,
    marian_route,
)

_HEAVY = os.environ.get("VTAI_RUN_HEAVY_SMOKE")
HELS_ = "Helsinki-NLP/"


class _Ret:
    def __init__(self, value):
        self.value = value

    def to(self, _device):
        return self.value


class _FakeTok:
    def __init__(self, model):
        self.model = model
        self.supported_language_codes = [">>pol<<"]

    def __call__(self, texts, **kw):
        return {"input_ids": _Ret(texts[0])}

    def batch_decode(self, gen, **kw):
        return [f"{self.model}:{gen}"]


class _FakeModel:
    def __init__(self, sleep=0.0):
        self._sleep = sleep

    def generate(self, **batch):
        if self._sleep:
            time.sleep(self._sleep)
        return batch["input_ids"]


def _cached(*models):
    names = set(models)
    return lambda m: m in names


def _marian(is_cached, *, sleep=0.0, hub_has=None):
    return MarianLiveTranslator(
        is_cached=is_cached, hub_has=hub_has,
        tokenizer_loader=lambda model: _FakeTok(model),
        model_loader=lambda model: _FakeModel(sleep))


class MarianLiveTranslatorTests(unittest.TestCase):
    def test_direct_leg_runs(self):
        tr = _marian(_cached(HELS_ + "opus-mt-en-it"))
        tr.prepare("en", "it")
        out = tr.translate("hello")
        self.assertTrue(out.ok)
        self.assertIn("opus-mt-en-it", out.text)

    def test_sentences_in_one_text_are_translated_one_by_one(self):
        tr = _marian(_cached(HELS_ + "opus-mt-en-it"))
        tr.prepare("en", "it")
        model = HELS_ + "opus-mt-en-it"
        self.assertEqual(tr.translate("Yes, I agree. I know Dr. Smith.").text,
                         f"{model}:Yes, I agree. {model}:I know Dr. Smith.")

    def test_pivot_translates_each_sentence_through_both_legs(self):
        first, second = HELS_ + "opus-mt-it-en", HELS_ + "opus-mt-tc-big-en-pt"
        tr = _marian(_cached(first, second))
        tr.prepare("it", "pt")
        self.assertEqual(tr.translate("Ciao a tutti. Come state oggi?").text,
                         f"{second}:{first}:Ciao a tutti. {second}:{first}:Come state oggi?")

    def test_pivot_runs_both_legs(self):
        tr = _marian(_cached(HELS_ + "opus-mt-it-en", HELS_ + "opus-mt-tc-big-en-pt"))
        tr.prepare("it", "pt")
        out = tr.translate("ciao")
        self.assertTrue(out.ok)
        self.assertIn("opus-mt-it-en", out.text)
        self.assertIn("opus-mt-tc-big-en-pt", out.text)

    def test_group_target_token_is_prepended(self):
        tr = _marian(_cached(HELS_ + "opus-mt-en-zlw"))
        tr.prepare("en", "pl")
        self.assertIn(">>pol<<", tr.translate("hello").text)

    def test_no_route_raises(self):
        tr = _marian(lambda m: False)
        with self.assertRaises(LiveTranslateError) as ctx:
            tr.prepare("it", "pt")
        self.assertEqual(ctx.exception.key, "marian_pair")

    def test_timeout_returns_failed_outcome(self):
        tr = _marian(_cached(HELS_ + "opus-mt-en-it"), sleep=0.5)
        tr.prepare("en", "it")
        out = tr.translate("hello", timeout_s=0.05)
        self.assertFalse(out.ok)
        self.assertEqual(out.error, "timeout")

    def test_make_translator_marian(self):
        tr = make_translator("marian", is_cached=_cached(HELS_ + "opus-mt-en-it"),
                             tokenizer_loader=lambda m: _FakeTok(m),
                             model_loader=lambda m: _FakeModel())
        self.assertIsInstance(tr, MarianLiveTranslator)

    def test_make_translator_google(self):
        self.assertIsInstance(make_translator("google"), GoogleLiveTranslator)

    def test_make_translator_deepl(self):
        self.assertIsInstance(make_translator("deepl", deepl_key="k"),
                              DeeplLiveTranslator)

    def test_make_translator_ollama(self):
        self.assertIsInstance(make_translator("ollama"), OllamaLiveTranslator)

    def test_make_translator_unknown_raises(self):
        with self.assertRaises(LiveTranslateError):
            make_translator("bing")


class GoogleLiveTranslatorTests(unittest.TestCase):
    def _google(self, fn):
        class _T:
            def translate(self, text):
                return fn(text)
        return GoogleLiveTranslator(translator_factory=lambda s, t: _T(),
                                    sleep=lambda _s: None)

    def test_translates(self):
        tr = self._google(lambda _t: "ciao")
        tr.prepare("en", "it")
        out = tr.translate("hello")
        tr.close()
        self.assertTrue(out.ok)
        self.assertEqual(out.text, "ciao")

    def test_rate_limit_is_classified_and_keeps_original(self):
        def boom(_t):
            raise RuntimeError("TooManyRequests: 429")
        tr = self._google(boom)
        tr.prepare("en", "it")
        out = tr.translate("hello")
        tr.close()
        self.assertFalse(out.ok)
        self.assertEqual(out.error, "rate_limited")
        self.assertEqual(out.text, "hello")

    def test_timeout_abandons_the_call(self):
        def slow(_t):
            time.sleep(0.5)
            return "x"
        tr = self._google(slow)
        tr.prepare("en", "it")
        out = tr.translate("hello", timeout_s=0.05)
        tr.close()
        self.assertFalse(out.ok)
        self.assertEqual(out.error, "timeout")


class _FakeResp:
    def __init__(self, status, payload=None):
        self.status_code = status
        self._payload = payload or {}

    def json(self):
        return self._payload


class DeeplLiveTranslatorTests(unittest.TestCase):
    def test_translates_over_free_endpoint(self):
        posts = []

        def post(url, data, headers, timeout):
            posts.append((url, dict(data), headers, timeout))
            return _FakeResp(200, {"translations": [{"text": "ciao"}]})

        tr = DeeplLiveTranslator(deepl_key="key:fx", post=post)
        tr.prepare("en", "it")
        out = tr.translate("hello")
        self.assertTrue(out.ok)
        self.assertEqual(out.text, "ciao")
        self.assertIn("api-free.deepl.com", posts[0][0])
        self.assertEqual(posts[0][3], (3, 5))

    def test_status_codes_map_to_error_kinds(self):
        for status, kind in ((429, "rate_limited"), (456, "quota"),
                             (403, "unavailable"), (500, "error")):
            tr = DeeplLiveTranslator(deepl_key="key",
                                     post=lambda *a, **k: _FakeResp(status))
            tr.prepare("en", "it")
            out = tr.translate("hi")
            self.assertFalse(out.ok)
            self.assertEqual(out.error, kind, status)
            self.assertEqual(out.text, "hi")

    def test_missing_key_raises_on_prepare(self):
        tr = DeeplLiveTranslator(deepl_key="")
        with self.assertRaises(LiveTranslateError) as ctx:
            tr.prepare("en", "it")
        self.assertEqual(ctx.exception.key, "deepl_key")

    def test_english_target_becomes_en_us_and_paid_endpoint(self):
        seen = {}

        def post(url, data, headers, timeout):
            seen["url"] = url
            seen["data"] = dict(data)
            return _FakeResp(200, {"translations": [{"text": "x"}]})

        tr = DeeplLiveTranslator(deepl_key="paidkey", post=post)
        tr.prepare("it", "en")
        tr.translate("ciao")
        self.assertEqual(seen["data"]["target_lang"], "EN-US")
        self.assertEqual(seen["data"]["source_lang"], "IT")
        self.assertIn("://api.deepl.com", seen["url"])


class OllamaLiveTranslatorTests(unittest.TestCase):
    @staticmethod
    def _ok_health(url, model):
        return (True, "", model)

    @staticmethod
    def _down_health(url, model):
        return (False, "daemon down", "")

    def test_translates(self):
        tr = OllamaLiveTranslator(
            model="qwen3:8b", health_check=self._ok_health,
            generate=lambda prompt, *, num_predict, timeout: "Ciao, come stai?")
        tr.prepare("en", "it")
        out = tr.translate("Hello, how are you?")
        tr.close()
        self.assertTrue(out.ok)
        self.assertEqual(out.text, "Ciao, come stai?")

    def test_http_requests_use_a_small_context_and_a_long_warm_up(self):
        from unittest import mock
        from videotranslator import live_translate as lt
        sent, urls = [], []

        class Resp:
            def raise_for_status(self):
                pass

            def json(self):
                return {"response": "Ciao"}

        def post(url, json, timeout):
            if url.endswith("/api/show"):
                return Resp()
            sent.append((json, timeout))
            urls.append(url)
            return Resp()

        import sys
        import types
        fake_requests = types.SimpleNamespace(post=post)
        tr = OllamaLiveTranslator(model="qwen3:32b", health_check=self._ok_health)
        with mock.patch.dict(sys.modules, {"requests": fake_requests}):
            tr.prepare("en", "it")
            out = tr.translate("Hello", timeout_s=3.0)
        self.assertTrue(out.ok)
        warm, translate = sent
        self.assertEqual(warm[1], (3.05, lt.LIVE_OLLAMA_WARMUP_S))
        self.assertEqual(translate[1], (3.05, 3.0))
        # the default http://localhost:11434 goes out as 127.0.0.1
        self.assertEqual(set(urls), {"http://127.0.0.1:11434/api/generate"})
        for payload, _timeout in sent:
            self.assertEqual(payload["options"]["num_ctx"], lt.LIVE_OLLAMA_NUM_CTX)
            self.assertFalse(payload["think"])

    LINE = "We do not know what they want from us."

    def _live_with_daemon(self, show, answer):
        """prepare() + translate() against a daemon answering ``answer(payload)``."""
        import sys
        import types
        from unittest import mock
        sent = []

        class Resp:
            def __init__(self, body):
                self._body = body

            def raise_for_status(self):
                pass

            def json(self):
                return self._body

        def post(url, json, timeout):
            if url.endswith("/api/show"):
                return Resp(show)
            sent.append(json)
            return Resp(answer(json))

        tr = OllamaLiveTranslator(model="qwen3:4b", health_check=self._ok_health)
        with mock.patch.dict(sys.modules, {"requests": types.SimpleNamespace(post=post)}):
            tr.prepare("en", "it")
            return tr, tr.translate(self.LINE), sent

    def test_model_that_always_reasons_is_reported_as_too_slow(self):
        leak = "Okay, let me tackle this dubbing translation request. The user wants"

        def answer(payload):
            if payload["think"]:
                return {"response": "", "thinking": leak, "done_reason": "length"}
            return {"response": leak, "done_reason": "length"}

        tr, out, sent = self._live_with_daemon({"thinking": {"values": [True]}}, answer)
        self.assertEqual((out.ok, out.error, out.text), (False, "timeout", self.LINE))
        self.assertTrue(all(p["think"] is True for p in sent))
        self.assertNotIn("/no_think", sent[-1]["prompt"])
        self.assertIn("too slow for live", tr.describe({"models": []}))

    def test_leaked_reasoning_is_not_shown(self):
        leak = "Okay, let me tackle this dubbing translation request. The user wants"
        _tr, out, sent = self._live_with_daemon({}, lambda p: {"response": leak})
        self.assertEqual((out.ok, out.error, out.text), (False, "error", self.LINE))
        self.assertEqual(len(sent), 2)          # warm-up + one call: no retry

    def test_a_line_left_as_it_is_does_not_count_as_an_engine_error(self):
        # Three errors in a row pause the live translation.
        _tr, out, _sent = self._live_with_daemon({}, lambda p: {"response": self.LINE})
        self.assertEqual((out.ok, out.error, out.text), (True, None, self.LINE))

    def test_describe_says_load_time_and_cpu_share(self):
        tr = OllamaLiveTranslator(model="qwen3:32b", health_check=self._ok_health,
                                  generate=lambda *a, **k: "x")
        tr.prepare("en", "it")
        tr._warmup_s = 38.9
        line = tr.describe({"models": [{"name": "qwen3:32b", "size": 21e9,
                                        "size_vram": 19.3e9, "context_length": 2048}]})
        self.assertEqual(line, "Ollama qwen3:32b, loaded in 38.9 s, 21.0 GB, 92% GPU / 8% CPU, "
                               "context 2048, part of the model runs on the CPU: slower sentences")
        full = tr.describe({"models": [{"name": "qwen3:32b", "size": 10e9, "size_vram": 10e9}]})
        self.assertEqual(full, "Ollama qwen3:32b, loaded in 38.9 s, 10.0 GB, 100% GPU / 0% CPU")
        self.assertEqual(tr.describe({"models": []}), "Ollama qwen3:32b, loaded in 38.9 s")

    def test_daemon_down_raises_on_prepare(self):
        tr = OllamaLiveTranslator(health_check=self._down_health,
                                  generate=lambda *a, **k: "x")
        with self.assertRaises(LiveTranslateError) as ctx:
            tr.prepare("en", "it")
        self.assertEqual(ctx.exception.key, "ollama")

    def test_timeout_keeps_original(self):
        def boom(prompt, *, num_predict, timeout):
            raise RuntimeError("HTTPSConnectionPool: Read timed out")
        tr = OllamaLiveTranslator(health_check=self._ok_health, generate=boom)
        tr.prepare("en", "it")
        out = tr.translate("Hello")
        self.assertFalse(out.ok)
        self.assertEqual(out.error, "timeout")
        self.assertEqual(out.text, "Hello")

    def test_empty_response_is_a_failure(self):
        tr = OllamaLiveTranslator(health_check=self._ok_health,
                                  generate=lambda *a, **k: "   ")
        tr.prepare("en", "it")
        out = tr.translate("Hello")
        self.assertFalse(out.ok)
        self.assertEqual(out.error, "error")


@unittest.skipUnless(_HEAVY, "heavy smoke: set VTAI_RUN_HEAVY_SMOKE=1")
class GoogleLiveTranslatorHeavyTests(unittest.TestCase):
    def test_real_en_to_it(self):
        # The unofficial free Google endpoint often rate-limits a host (a first
        # call can already return TooManyRequests). The contract is that the real
        # call never raises and returns a well-formed Outcome: a real translation
        # when it succeeds, or the original text with a known error kind when the
        # endpoint refuses.
        tr = GoogleLiveTranslator()
        tr.prepare("en", "it")
        out = tr.translate("Hello, how are you?", timeout_s=15.0)
        tr.close()
        self.assertIsInstance(out.text, str)
        if out.ok:
            self.assertNotEqual(out.text.strip().lower(), "hello, how are you?")
        else:
            self.assertIn(out.error,
                          ("rate_limited", "quota", "timeout", "unavailable", "error"))
            self.assertEqual(out.text, "Hello, how are you?")


@unittest.skipUnless(_HEAVY, "heavy smoke: set VTAI_RUN_HEAVY_SMOKE=1")
class MarianLiveTranslatorHeavyTests(unittest.TestCase):
    def test_real_en_to_it(self):
        tr = MarianLiveTranslator(hub_has=lambda m: True, is_cached=lambda m: False)
        tr.prepare("en", "it")
        out = tr.translate("Hello, how are you today?", timeout_s=60.0)
        tr.close()
        self.assertTrue(out.ok, out.error)
        self.assertTrue(out.text.strip())
        self.assertNotEqual(out.text.strip().lower(), "hello, how are you today?")


HELS = "Helsinki-NLP/"


def _cached(*models):
    names = set(models)
    return lambda m: m in names


NONE_CACHED = lambda m: False


class MarianRouteTests(unittest.TestCase):
    def test_direct_en_to_it_single_leg(self):
        route = marian_route("en", "it", hub_has=None,
                             is_cached=_cached(HELS + "opus-mt-en-it"))
        self.assertIsNotNone(route)
        self.assertFalse(route.pivot)
        self.assertEqual([leg.model for leg in route.legs], [HELS + "opus-mt-en-it"])

    def test_direct_pair_prefers_plain_over_pivot(self):
        route = marian_route("it", "es", hub_has=None,
                             is_cached=_cached(HELS + "opus-mt-it-es"))
        self.assertFalse(route.pivot)
        self.assertEqual(route.legs[0].model, HELS + "opus-mt-it-es")

    def test_tc_big_pair_en_to_pt(self):
        route = marian_route("en", "pt", hub_has=None,
                             is_cached=_cached(HELS + "opus-mt-tc-big-en-pt"))
        self.assertFalse(route.pivot)
        self.assertEqual(route.legs[0].model, HELS + "opus-mt-tc-big-en-pt")

    def test_group_pair_en_to_pl_carries_target_tokens(self):
        route = marian_route("en", "pl", hub_has=None,
                             is_cached=_cached(HELS + "opus-mt-en-zlw"))
        self.assertEqual(route.legs[0].model, HELS + "opus-mt-en-zlw")
        self.assertIn(">>pol<<", route.legs[0].target_token_candidates)

    def test_pivot_it_to_pt(self):
        route = marian_route(
            "it", "pt", hub_has=None,
            is_cached=_cached(HELS + "opus-mt-it-en", HELS + "opus-mt-tc-big-en-pt"))
        self.assertTrue(route.pivot)
        self.assertEqual([leg.model for leg in route.legs],
                         [HELS + "opus-mt-it-en", HELS + "opus-mt-tc-big-en-pt"])

    def test_norwegian_pivot_uses_group_models(self):
        route = marian_route(
            "en", "no", hub_has=None,
            is_cached=_cached(HELS + "opus-mt-tc-big-en-gmq"))
        self.assertEqual(route.legs[0].model, HELS + "opus-mt-tc-big-en-gmq")
        self.assertIn(">>nob<<", route.legs[0].target_token_candidates)

    def test_hub_direct_when_online(self):
        route = marian_route("it", "es", hub_has=_cached(HELS + "opus-mt-it-es"),
                             is_cached=NONE_CACHED)
        self.assertFalse(route.pivot)
        self.assertEqual(route.legs[0].model, HELS + "opus-mt-it-es")

    def test_offline_without_cache_gives_no_route(self):
        self.assertIsNone(marian_route("it", "pt", hub_has=None, is_cached=NONE_CACHED))

    def test_same_language_has_no_route(self):
        self.assertIsNone(marian_route("it", "it", hub_has=None, is_cached=NONE_CACHED))

    def test_zh_cn_normalizes_to_zh(self):
        route = marian_route("en", "zh-CN", hub_has=None,
                             is_cached=_cached(HELS + "opus-mt-en-zh"))
        self.assertEqual(route.legs[0].model, HELS + "opus-mt-en-zh")


class EnLegsTableTests(unittest.TestCase):
    def test_every_non_english_project_code_is_covered(self):
        # 26 project languages minus English, with Norwegian normalized to nb.
        expected = {
            "ar", "cs", "da", "de", "el", "es", "fi", "fr", "hi", "hu", "id",
            "it", "ja", "ko", "nl", "nb", "pl", "pt", "ro", "ru", "sv", "tr",
            "uk", "vi", "zh",
        }
        self.assertEqual(set(EN_LEGS), expected)

    def test_each_entry_has_both_directions(self):
        for code, (to_en, from_en) in EN_LEGS.items():
            self.assertIsNotNone(to_en, code)
            self.assertIsNotNone(from_en, code)


class MarianIsCachedTests(unittest.TestCase):
    def test_all_legs_cached(self):
        route = MarianRoute((MarianLeg("a"), MarianLeg("b")), True)
        self.assertTrue(marian_is_cached(route, loader=_cached("a", "b")))

    def test_missing_leg_is_not_cached(self):
        route = MarianRoute((MarianLeg("a"), MarianLeg("b")), True)
        self.assertFalse(marian_is_cached(route, loader=_cached("a")))


class ClassifyOnlineErrorTests(unittest.TestCase):
    """The texts requests really raises, reproduced against local sockets.

    The Ollama URL ends in /api/generate: a bare "rate" in the text turned a
    connect timeout on a swapping PC into "rate_limited" (seen on the Windows VM
    with qwen3:32b, 28/09/2026).
    """

    def _kind(self, name, message):
        from videotranslator.live_translate import _classify_online_error
        return _classify_online_error(type(name, (Exception,), {})(message))

    def test_a_connect_timeout_is_a_timeout(self):
        self.assertEqual(self._kind("ConnectTimeout", (
            "HTTPConnectionPool(host='localhost', port=11434): Max retries exceeded with url: "
            "/api/generate (Caused by ConnectTimeoutError(<HTTPConnection(host='localhost', "
            "port=11434) at 0x1>, 'Connection to localhost timed out. (connect timeout=3.05)'))")),
            "timeout")

    def test_a_refused_connection_is_unavailable(self):
        self.assertEqual(self._kind("ConnectionError", (
            "HTTPConnectionPool(host='127.0.0.1', port=11434): Max retries exceeded with url: "
            "/api/generate (Caused by NewConnectionError(\"HTTPConnection(host='127.0.0.1', "
            "port=11434): Failed to establish a new connection: [WinError 10061]\"))")),
            "unavailable")

    def test_a_read_timeout_is_a_timeout(self):
        self.assertEqual(self._kind("ReadTimeout", (
            "HTTPConnectionPool(host='localhost', port=11434): Read timed out. "
            "(read timeout=3.0)")), "timeout")

    def test_real_rate_limits_and_quotas_keep_their_kind(self):
        for name, message, kind in (
                ("TooManyRequests", "You made too many requests to the server.", "rate_limited"),
                ("HTTPError", "429 Client Error: Too Many Requests for url: /translate",
                 "rate_limited"),
                ("RuntimeError", "rate limit exceeded", "rate_limited"),
                ("HTTPError", "456 Client Error: Quota Exceeded", "quota")):
            with self.subTest(message=message):
                self.assertEqual(self._kind(name, message), kind)

    def test_numbers_inside_ports_and_urls_are_not_statuses(self):
        self.assertEqual(self._kind("RuntimeError", "port=14290 closed the stream"), "error")


class TimeoutsTests(unittest.TestCase):
    def test_expected_keys(self):
        self.assertEqual(set(TIMEOUTS_S),
                         {"marian", "ollama_delayed", "ollama_live", "google", "deepl"})


class ModelWeightHeuristicTests(unittest.TestCase):
    def test_estimate_extracts_the_billions_size(self):
        self.assertEqual(estimate_model_params_b("qwen3:8b"), 8.0)
        self.assertEqual(estimate_model_params_b("qwen3:32b"), 32.0)
        self.assertEqual(estimate_model_params_b("qwen2.5:14b"), 14.0)
        self.assertEqual(estimate_model_params_b("llama3.1:8b"), 8.0)
        self.assertEqual(estimate_model_params_b("deepseek-r1:70b"), 70.0)
        self.assertEqual(estimate_model_params_b("phi3:3.8b"), 3.8)

    def test_estimate_is_none_without_a_size(self):
        for name in ("qwen3", "llama3.1", "", None, "mistral:latest"):
            with self.subTest(name=name):
                self.assertIsNone(estimate_model_params_b(name))

    def test_estimate_ignores_a_version_or_quant_token(self):
        # A version number ("2.5") or a "bit" word is not a parameter size.
        self.assertIsNone(estimate_model_params_b("model:8bit"))
        self.assertEqual(estimate_model_params_b("mistral:7b-instruct-q4_0"), 7.0)

    def test_estimate_counts_mixture_of_experts_total(self):
        self.assertEqual(estimate_model_params_b("mixtral:8x7b"), 56.0)
        self.assertEqual(estimate_model_params_b("mixtral:8x22b"), 176.0)
        # A plain size still resolves to its own number, not a product.
        self.assertEqual(estimate_model_params_b("qwen3:8b"), 8.0)

    def test_mixture_of_experts_is_heavy_while_a_small_dense_model_is_not(self):
        self.assertTrue(is_model_heavy_for_live("mixtral:8x7b"))
        self.assertTrue(is_model_heavy_for_live("mixtral:8x22b"))
        self.assertFalse(is_model_heavy_for_live("qwen3:8b"))

    def test_estimate_ignores_the_active_parameter_suffix_of_a_moe_tag(self):
        # Ollama's mixture-of-experts tags add the parameters active per token as
        # "a<N>b" after the total ("qwen3:30b-a3b": 30B in all, 3B active). The
        # whole model is loaded, so the size is the total, never the suffix. A
        # decimal suffix ("a2.7b") pins the dot of the boundary: without it the
        # "7b" right after the dot would read as a 7B size.
        for name, size in (("qwen3:30b-a3b", 30.0),
                           ("qwen3:30b-a3b-q4_K_M", 30.0),
                           ("qwen3:235b-a22b", 235.0),
                           ("qwen3:30b-a2.7b", 30.0),
                           ("hf.co/unsloth/Qwen3-30B-A3B-GGUF:Q4_K_M", 30.0)):
            with self.subTest(name=name):
                self.assertEqual(estimate_model_params_b(name), size)

    def test_estimate_is_none_when_a_moe_name_carries_only_the_active_suffix(self):
        # Qwen1.5-MoE-A2.7B is 14.3B in all, but its name only carries the 2.7B
        # active per token: no size is exposed, so there is no guess, neither
        # the suffix nor the "7B" right after its dot.
        self.assertIsNone(
            estimate_model_params_b("hf.co/Qwen/Qwen1.5-MoE-A2.7B-Chat-GGUF"))

    def test_a_moe_name_with_only_a_large_active_count_is_still_heavy(self):
        # Some MoE tags expose only the active parameters ("a<N>b"), never the
        # total: Hunyuan-A13B is 80B in all with 13B active. estimate stays None
        # (the total is unknown, see the test above), but the active count alone
        # is a true lower bound: 13B already clears the 9B threshold, so the whole
        # model, larger still, is certainly too heavy. The heavy check reads that
        # lower bound even though estimate cannot.
        name = "hf.co/tencent/Hunyuan-A13B-Instruct-GGUF:Q4_K_M"
        self.assertIsNone(estimate_model_params_b(name))
        self.assertTrue(is_model_heavy_for_live(name))

    def test_a_small_active_count_alone_is_never_heavy(self):
        # Qwen1.5-MoE-A2.7B is 14.3B in all but only 2.7B active. With no total
        # in the name the active count is all we have, and 2.7B is below the
        # threshold, so the model is not flagged: a lower bound under the
        # threshold proves nothing, and there must be no false alarm.
        self.assertFalse(
            is_model_heavy_for_live("hf.co/Qwen/Qwen1.5-MoE-A2.7B-Chat-GGUF"))

    def test_moe_with_an_active_parameter_suffix_is_heavy(self):
        # 30B in all (~18 GB to load), well above the 9B live threshold.
        for name in ("qwen3:30b-a3b", "qwen3:30b-a3b-q4_K_M", "qwen3:30b-a2.7b"):
            with self.subTest(name=name):
                self.assertTrue(is_model_heavy_for_live(name))

    def test_estimate_reads_a_size_in_the_family_part(self):
        # A Hugging Face GGUF reference carries the size in the repository name,
        # after a version number ("2.5") that must not be read as the size.
        self.assertEqual(
            estimate_model_params_b("hf.co/bartowski/Qwen2.5-7B-Instruct-GGUF:Q4_K_M"), 7.0)

    def test_estimate_handles_case_and_surrounding_space(self):
        self.assertEqual(estimate_model_params_b("  Qwen3:32B  "), 32.0)
        self.assertEqual(estimate_model_params_b("LLAMA3:8B"), 8.0)

    def test_heavy_uses_the_threshold(self):
        self.assertFalse(is_model_heavy_for_live("qwen3:8b"))    # 8 <= 9
        self.assertTrue(is_model_heavy_for_live("qwen2.5:14b"))
        self.assertTrue(is_model_heavy_for_live("gemma2:27b"))
        self.assertTrue(is_model_heavy_for_live("qwen3:30b"))
        self.assertTrue(is_model_heavy_for_live("qwen3:32b"))
        self.assertTrue(is_model_heavy_for_live("llama3:70b"))

    def test_unknown_size_is_never_heavy(self):
        self.assertFalse(is_model_heavy_for_live("qwen3"))
        self.assertFalse(is_model_heavy_for_live(""))
        self.assertFalse(is_model_heavy_for_live(None))

    def test_default_threshold_is_nine_billion(self):
        self.assertEqual(LIVE_HEAVY_PARAMS_B, 9.0)
        self.assertFalse(is_model_heavy_for_live("x:9b"))         # exactly 9, not heavy
        self.assertTrue(is_model_heavy_for_live("x:10b"))


if __name__ == "__main__":
    unittest.main()
