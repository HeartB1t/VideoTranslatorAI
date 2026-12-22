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
_TASK_RE = re.compile(r"\btranslat\w+|\bdubbing\b|\baudio slot\b", re.IGNORECASE)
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


def _is_reasoning(text: str, source_text: str, target: str) -> bool:
    opening = _OPENING_RE.match(text)
    if not opening:
        return False
    about_the_task = bool(_TASK_RE.search(text))
    if target == "en":
        # A speaker may really say this: leaked reasoning is much longer.
        return about_the_task and len(text) > max(120, 4 * len(source_text))
    # Elsewhere only a quote of the source can open in English like this.
    return about_the_task or opening.group().casefold() not in source_text.casefold()


def translation_problem(
    output: str, source_text: str, source_lang: str, target_lang: str,
) -> str | None:
    """Why ``output`` cannot be the translation of ``source_text``, or None."""
    text = _URL_RE.sub(" ", output or "").strip()
    source, target = _norm(source_lang), _norm(target_lang)
    if _is_reasoning(text, source_text, target):
        return REASONING
    if not source_text or source == target:
        return None
    # Names, titles and acronyms are capitalised, and stay as they are.
    words = set(_WORD_RE.findall(text))
    ordinary = sum(1 for word in words if word.islower() and len(word) > 1)
    caseless = sum(len(word) for word in words if word.lower() == word.upper())
    sentence = (ordinary >= 4 or (ordinary >= 2 and text[-1] in ".!?\u2026")
                or caseless >= 8)
    answer, original = (" ".join(_WORD_RE.findall(t.casefold())) for t in (text, source_text))
    copied = answer in original
    if copied and sentence and source not in ("", "auto"):
        return UNTRANSLATED
    if ((ordinary or caseless >= 2) and (not copied or sentence or caseless >= 2)
            and not re.search(f"[{_SCRIPT_LETTERS.get(target, _LATIN)}]", text)):
        return WRONG_SCRIPT
    return None
