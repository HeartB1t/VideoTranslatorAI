"""Behaviour of the Ollama translation orchestrator, with a fake daemon."""

import unittest
from unittest import mock

import requests

from videotranslator import ollama_translate as target
from videotranslator.quality_flags import (
    FLAG_LENGTH_UNFIT,
    FLAG_TRANSLATION_FALLBACK,
    compute_segment_quality_flags,
)

URL = "http://localhost:11434"


class _FakeOllama:
    """Stands in for ``requests.post``: answers by prompt kind, records payloads."""

    #: What Ollama 0.40 lists under "thinking" for qwen3:8b.
    show = {"thinking": {"values": [False, True], "default": True}}

    def __init__(self, translate, rewrite=None, verify=None):
        self.translate = translate
        self.rewrite = rewrite
        self.verify = verify
        self.payloads = []

    def __call__(self, url, json, timeout):
        if url.endswith("/api/show"):
            response = mock.Mock()
            response.raise_for_status.return_value = None
            response.json.return_value = self.show
            return response
        self.payloads.append(json)
        prompt = json["prompt"]
        if "You are a translation verifier" in prompt:
            reply = self.verify(prompt)
        elif "too long for the audio slot" in prompt:
            reply = self.rewrite(prompt)
        else:
            reply = self.translate(prompt)
        if isinstance(reply, BaseException):
            raise reply
        response = mock.Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = self.body(json, reply)
        return response

    def body(self, payload, reply):
        return {"response": reply}

    def kinds(self):
        out = []
        for p in self.payloads:
            if "You are a translation verifier" in p["prompt"]:
                out.append("verify")
            elif "too long for the audio slot" in p["prompt"]:
                out.append("rewrite")
            else:
                out.append("translate")
        return out


# Written by qwen3:4b in "response" when asked with think=false.
LEAK = ("Okay, let me tackle this dubbing translation request. The user wants a professional "
        "Italian dubbing translation that's concise, around 8.8 seconds when spoken, ")


class _FakeThinkingOnly(_FakeOllama):
    """qwen3:4b as the real daemon serves it: think=false is ignored."""

    show = {"thinking": {"values": [True], "default": True}}

    def body(self, payload, reply):
        if not payload.get("think"):
            return {"response": LEAK, "done_reason": "length"}
        if payload["options"]["num_predict"] < 4096:
            return {"response": "", "thinking": LEAK, "done_reason": "length"}
        return {"response": reply, "thinking": LEAK, "done_reason": "stop"}


def _seg(text, start=0.0, end=3.0, **extra):
    return {"start": start, "end": end, "text": text, **extra}


class TranslateWithOllamaTests(unittest.TestCase):
    def _run(self, segments, fake, *, health=(True, "", "qwen3:8b"), **kwargs):
        kwargs.setdefault("use_document_context", False)
        with mock.patch.object(target, "_ollama_health_check", return_value=health), \
                mock.patch("requests.post", fake), \
                mock.patch("builtins.print"):
            return target.translate_with_ollama(segments, "en", "it", api_url=URL, **kwargs)

    def test_translates_each_segment_with_the_shared_schema(self):
        fake = _FakeOllama(translate=lambda p: "Ciao mondo.")
        out = self._run([_seg("Hello world.", speaker="SPEAKER_01"), _seg("   ")], fake)

        self.assertEqual(out[0]["text_src"], "Hello world.")
        self.assertEqual(out[0]["text_tgt"], "Ciao mondo.")
        self.assertEqual(out[0]["speaker"], "SPEAKER_01")
        self.assertEqual((out[0]["start"], out[0]["end"]), (0.0, 3.0))
        self.assertGreater(out[0]["_target_chars"], 0)
        self.assertFalse(out[0]["_length_retry_attempted"])
        self.assertEqual(out[1]["text_tgt"], "")
        self.assertEqual(fake.kinds(), ["translate"])

    def test_daemon_down_raises_before_any_segment(self):
        fake = _FakeOllama(translate=lambda p: "x")
        with self.assertRaises(RuntimeError):
            self._run([_seg("Hello.")], fake, health=(False, "Ollama not reachable", ""))
        self.assertEqual(fake.payloads, [])

    def test_resolved_model_replaces_missing_one(self):
        fake = _FakeOllama(translate=lambda p: "Ciao.")
        self._run([_seg("Hi.")], fake, model="qwen3:14b",
                  health=(True, "using qwen3:8b", "qwen3:8b"))
        self.assertEqual(fake.payloads[0]["model"], "qwen3:8b")

    def test_qwen3_disables_thinking_and_others_do_not_send_the_flag(self):
        qwen = _FakeOllama(translate=lambda p: "Ciao.")
        self._run([_seg("Hi.")], qwen, model="qwen3:8b")
        self.assertIs(qwen.payloads[0]["think"], False)
        self.assertEqual(qwen.payloads[0]["options"]["temperature"], 0.7)
        self.assertNotIn("num_ctx", qwen.payloads[0]["options"])

        llama = _FakeOllama(translate=lambda p: "Ciao.")
        self._run([_seg("Hi.")], llama, model="llama3:8b", health=(True, "", "llama3:8b"))
        self.assertNotIn("think", llama.payloads[0])
        self.assertEqual(llama.payloads[0]["options"]["temperature"], 0.3)

    def test_model_that_always_reasons_is_asked_with_thinking_on(self):
        fake = _FakeThinkingOnly(translate=lambda p: "Non mi piace.",
                                 verify=lambda p: "Non mi piace.")
        segs = [_seg("I do not like it.") for _ in range(5)]
        out = self._run(segs, fake, model="qwen3:4b", health=(True, "", "qwen3:4b"),
                        use_document_context=True)
        self.assertEqual({e["text_tgt"] for e in out}, {"Non mi piace."})
        self.assertFalse(any(e.get("_quality_flags") for e in out))
        self.assertEqual(len(fake.payloads), 11)       # summary + 5 x (translate + verify)
        for payload in fake.payloads:
            self.assertIs(payload["think"], True)
            self.assertNotIn("/no_think", payload["prompt"])
            self.assertGreaterEqual(payload["options"]["num_predict"], 8192)
            self.assertGreater(payload["options"]["num_ctx"], payload["options"]["num_predict"])

    def test_model_that_always_reasons_and_never_answers_stops_the_engine(self):
        fake = _FakeThinkingOnly(translate=lambda p: requests.ReadTimeout("read timeout=360"))
        with self.assertRaisesRegex(RuntimeError, "too slow"):
            self._run([_seg("Hello there.") for _ in range(50)], fake, model="qwen3:4b",
                      health=(True, "", "qwen3:4b"))
        self.assertEqual(len(fake.payloads), 2)

    def test_model_that_always_reasons_stops_also_after_a_first_answer(self):
        for failure in (requests.ReadTimeout("read timeout=360"), ""):
            with self.subTest(failure=failure):
                answers = iter(["Ciao a tutti."])
                fake = _FakeThinkingOnly(translate=lambda p: next(answers, failure))
                with self.assertRaisesRegex(RuntimeError, "too slow"):
                    self._run([_seg("Hello there.") for _ in range(30)], fake,
                              model="qwen3:4b", health=(True, "", "qwen3:4b"))
                self.assertLessEqual(len(fake.payloads), 5)

    def test_model_that_always_reasons_survives_isolated_failures(self):
        # Two lines without an answer, or handed back as they are, must not throw
        # away the ones already translated.
        source = "Where are you going?"
        for failure in (requests.ReadTimeout("read timeout=360"), source):
            with self.subTest(failure=failure):
                fake = _FakeThinkingOnly(translate=lambda p: next(answers, failure))
                answers = iter(["Dove vai?"] * 4)
                out = self._run([_seg(source) for _ in range(7)], fake, model="qwen3:4b",
                                health=(True, "", "qwen3:4b"))
                self.assertEqual([e["text_tgt"] for e in out], ["Dove vai?"] * 4 + [source] * 3)
                self.assertEqual(out[6]["_quality_flags"], [FLAG_TRANSLATION_FALLBACK])

    def test_timeouts_of_other_models_stay_per_segment(self):
        fake = _FakeOllama(translate=lambda p: requests.ReadTimeout("read timeout=120"))
        out = self._run([_seg("Hello there.") for _ in range(4)], fake)
        self.assertEqual(len(fake.payloads), 4)
        self.assertEqual(out[3]["_quality_flags"], [FLAG_TRANSLATION_FALLBACK])

    def test_leaked_reasoning_is_asked_again_with_thinking_on(self):
        class Undetected(_FakeThinkingOnly):
            show = {}                                  # daemon without the modes list

        fake = Undetected(translate=lambda p: "Ciao a tutti.")
        out = self._run([_seg("Good evening.")], fake)
        self.assertEqual(out[0]["text_tgt"], "Ciao a tutti.")
        self.assertNotIn("_quality_flags", out[0])
        self.assertEqual([p["think"] for p in fake.payloads], [False, True])
        self.assertNotIn("/no_think", fake.payloads[1]["prompt"])

    def test_leaked_reasoning_twice_goes_to_the_fallback(self):
        fake = _FakeOllama(translate=lambda p: LEAK)
        out = self._run([_seg("Good evening.")], fake, fallback_fn=lambda s: "Ciao (google).")
        self.assertEqual(out[0]["text_tgt"], "Ciao (google).")
        self.assertEqual(out[0]["_quality_flags"], [FLAG_TRANSLATION_FALLBACK])
        self.assertEqual(len(fake.payloads), 2)

    def test_answer_in_the_source_language_is_retried_then_flagged(self):
        # Seen with qwen3:1.7b.
        source = "Stuff it into you, his belly counseled him."
        answers = iter([source, "Riempiti, gli consigliava la pancia."])
        fake = _FakeOllama(translate=lambda p: next(answers))
        out = self._run([_seg(source)], fake)
        self.assertEqual(out[0]["text_tgt"], "Riempiti, gli consigliava la pancia.")
        self.assertNotIn("_quality_flags", out[0])

        stubborn = _FakeOllama(translate=lambda p: source)
        out = self._run([_seg(source)], stubborn)
        self.assertEqual(out[0]["_quality_flags"], [FLAG_TRANSLATION_FALLBACK])
        self.assertEqual(len(stubborn.payloads), 2)

    def test_name_kept_as_is_costs_no_retry(self):
        fake = _FakeOllama(translate=lambda p: "The Lord of the Rings")
        out = self._run([_seg("The Lord of the Rings")], fake)
        self.assertEqual(len(fake.payloads), 1)
        self.assertNotIn("_quality_flags", out[0])

    def test_leak_in_rewrite_and_verification_keeps_the_first_translation(self):
        first = "Questa non e' affatto una frase breve per uno slot audio cosi' corto."
        short_leak = "Okay, the user wants the translation now."
        fake = _FakeOllama(translate=lambda p: first, rewrite=lambda p: short_leak,
                           verify=lambda p: LEAK)
        out = self._run([_seg("This is not a short sentence for such a slot.", end=1.0)], fake)
        self.assertEqual(out[0]["text_tgt"], first)
        self.assertEqual(out[0]["_quality_flags"], [FLAG_LENGTH_UNFIT])

    def test_leaked_summary_is_not_used_as_context(self):
        fake = _FakeOllama(
            translate=lambda p: LEAK if "SEMANTIC SUMMARY" in p else "Ciao a tutti.")
        out = self._run([_seg("Good evening.") for _ in range(5)], fake,
                        use_document_context=True)
        self.assertEqual(out[0]["text_tgt"], "Ciao a tutti.")
        self.assertFalse(any("GLOBAL CONTEXT" in p["prompt"] for p in fake.payloads))

    def test_failed_segment_uses_fallback_and_is_flagged(self):
        fake = _FakeOllama(translate=lambda p: RuntimeError("boom"))
        seg = _seg("Hello.")
        out = self._run([seg], fake, fallback_fn=lambda s: "Ciao (google).")
        self.assertEqual(out[0]["text_tgt"], "Ciao (google).")
        self.assertIn(FLAG_TRANSLATION_FALLBACK, compute_segment_quality_flags(seg))

    def test_failed_segment_without_fallback_keeps_source(self):
        fake = _FakeOllama(translate=lambda p: "")
        out = self._run([_seg("Hello.")], fake)
        self.assertEqual(out[0]["text_tgt"], "Hello.")

    def test_over_budget_translation_is_rewritten_shorter(self):
        long_it = "Questa e' una traduzione davvero troppo lunga per lo slot audio breve."
        fake = _FakeOllama(translate=lambda p: long_it, rewrite=lambda p: "Troppo lunga.")
        out = self._run([_seg("Too long.", end=1.0)], fake)
        self.assertEqual(out[0]["text_tgt"], "Troppo lunga.")
        self.assertTrue(out[0]["_length_retry_attempted"])
        self.assertTrue(out[0]["_length_retry_succeeded"])
        self.assertEqual(fake.kinds(), ["translate", "rewrite"])

    def test_rewrite_that_stays_long_flags_length_unfit(self):
        long_it = "Questa e' una traduzione davvero troppo lunga per lo slot audio breve."
        fake = _FakeOllama(translate=lambda p: long_it, rewrite=lambda p: long_it)
        seg = _seg("Too long for this.", end=1.0)
        out = self._run([seg], fake)
        self.assertTrue(out[0]["_length_retry_attempted"])
        self.assertFalse(out[0]["_length_retry_succeeded"])
        self.assertIn(FLAG_LENGTH_UNFIT, out[0].get("_quality_flags", []))

    def test_commentary_outlier_is_truncated_to_first_sentence(self):
        rambling = ("Ciao. " + "Nota: questa traduzione contiene un commento lungo " * 6).strip()
        fake = _FakeOllama(translate=lambda p: rambling, rewrite=lambda p: rambling)
        out = self._run([_seg("Hi.", end=20.0)], fake)
        self.assertEqual(out[0]["text_tgt"], "Ciao.")

    def test_negation_triggers_cove_and_accepts_its_correction(self):
        fake = _FakeOllama(translate=lambda p: "Mi piace.", verify=lambda p: "Non mi piace.")
        out = self._run([_seg("I do not like it.")], fake)
        self.assertEqual(fake.kinds(), ["translate", "verify"])
        self.assertEqual(out[0]["text_tgt"], "Non mi piace.")

    def test_cove_disabled_makes_no_verification_call(self):
        fake = _FakeOllama(translate=lambda p: "Mi piace.", verify=lambda p: "Non mi piace.")
        out = self._run([_seg("I do not like it.")], fake, use_cove=False)
        self.assertEqual(fake.kinds(), ["translate"])
        self.assertEqual(out[0]["text_tgt"], "Mi piace.")

    def test_cove_http_error_keeps_first_translation(self):
        fake = _FakeOllama(translate=lambda p: "Non mi piace.",
                           verify=lambda p: RuntimeError("timeout"))
        out = self._run([_seg("I do not like it.")], fake)
        self.assertEqual(out[0]["text_tgt"], "Non mi piace.")


if __name__ == "__main__":
    unittest.main()
