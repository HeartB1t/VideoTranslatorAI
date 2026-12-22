"""Detect Ollama answers that are not a translation at all.

Three failures seen with small or reasoning models: the English chain-of-thought
instead of the answer, the source sentence handed back, and an answer in another
script. All look like valid text, so nothing else in the pipeline notices.

A rejected line keeps its source text, so a false alarm must be harmless. That is
why there is no guess of the answer's language: a correct translation may quote
the source. A verbatim copy is safe to reject, as keeping the source gives the
same text and only adds the warning.
"""

from __future__ import annotations

import re

REASONING = "model reasoning instead of the translation"
UNTRANSLATED = "answer still in the source language"
WRONG_SCRIPT = "answer not in the target language"

_OPENING_RE = re.compile(
    r"(?:(?:okay|ok|alright|hmm|right|so|well|first|now)\b[,.]*\s+)*"
    r"(?:the user\b|we (?:are given|need to|have to)\b|i (?:need|have) to\b|let me\b|let'?s\b|let us\b)",
    re.IGNORECASE,
)
_TASK_RE = re.compile(
    r"\bthe user (?:wants|needs|is asking|asked|asks|gave|provided)\b|\baudio slot\b"
    r"|\b(?:dubbing|previous|italian) translation\b|\btranslation request\b",
    re.IGNORECASE,
)
_URL_RE = re.compile(r"\S*(?:://|www\.)\S*", re.IGNORECASE)
_WORD_RE = re.compile(r"[^\W\d_]+")
_LATIN = "A-Za-z\u00c0-\u024f\u1e00-\u1eff"
_SCRIPT_LETTERS = {
    "ar": "\u0600-\u06ff", "el": "\u0370-\u03ff\u1f00-\u1fff", "hi": "\u0900-\u097f",
    "ja": "\u3041-\u30ff\u3400-\u9fff", "ko": "\uac00-\ud7af", "ru": "\u0400-\u04ff",
    "uk": "\u0400-\u04ff", "zh": "\u3400-\u9fff",
}


def _norm(code: str | None) -> str:
    base = (code or "").lower().split("-")[0]
    return "da" if base in ("no", "nb", "nn") else base     # often spelled alike


def _is_sentence(text: str) -> bool:
    """At least four different ordinary words: names and titles are capitalised, and the
    scripts without capitals count about two letters as one word."""
    words = set(_WORD_RE.findall(text))
    lower = sum(1 for word in words if word.islower())
    caseless = sum(len(word) for word in words if not (word.islower() or word.lower() != word))
    return lower + caseless // 2 >= 4


def translation_problem(
    output: str, source_text: str, source_lang: str, target_lang: str,
) -> str | None:
    """Why ``output`` cannot be the translation of ``source_text``, or None."""
    text = _URL_RE.sub(" ", output or "").strip()
    source, target = _norm(source_lang), _norm(target_lang)
    # In English a speaker may really say this: leaked reasoning is much longer.
    if (_OPENING_RE.match(text) and _TASK_RE.search(text)
            and (target != "en" or len(text) > max(120, 4 * len(source_text)))):
        return REASONING
    if not source_text or not _is_sentence(text) or source == target:
        return None
    answer, original = (" ".join(_WORD_RE.findall(t.casefold())) for t in (text, source_text))
    if source not in ("", "auto") and answer in original:
        return UNTRANSLATED
    if not re.search(f"[{_SCRIPT_LETTERS.get(target, _LATIN)}]", text):
        return WRONG_SCRIPT
    return None
