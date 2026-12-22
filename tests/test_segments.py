import unittest

from videotranslator.segments import (
    join_sentences,
    merge_short_segments,
    split_on_punctuation,
    split_sentences,
    translation_units,
)


class SegmentTests(unittest.TestCase):
    def test_split_on_latin_sentence_boundary(self):
        segments = [{"start": 0.0, "end": 4.0, "text": "Hello. World."}]

        out = split_on_punctuation(segments)

        self.assertEqual([s["text"] for s in out], ["Hello.", "World."])
        self.assertAlmostEqual(out[0]["start"], 0.0)
        self.assertGreater(out[0]["end"], out[0]["start"])
        self.assertAlmostEqual(out[-1]["end"], 4.0)

    def test_does_not_split_decimal(self):
        segments = [{"start": 0.0, "end": 4.0, "text": "Version 3.14 works."}]

        out = split_on_punctuation(segments)

        self.assertEqual(len(out), 1)

    def test_merge_short_previous_segment(self):
        segments = [
            {"start": 0.0, "end": 1.0, "text": "This is"},
            {"start": 1.5, "end": 4.0, "text": "one sentence."},
        ]

        out = merge_short_segments(segments)

        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["text"], "This is one sentence.")

    def test_merge_orphan_tail_fragment(self):
        segments = [
            {"start": 0.0, "end": 5.0, "text": "I used to work"},
            {"start": 6.0, "end": 7.5, "text": "for fun."},
        ]

        out = merge_short_segments(segments)

        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["text"], "I used to work for fun.")


class SplitSentencesTests(unittest.TestCase):
    def _check(self, lang, *expected, sep=" "):
        self.assertEqual(split_sentences(sep.join(expected), lang), list(expected))

    def test_splits_sentences(self):
        self._check("en", "We build the Gateway.", "It's a module, and we want landers")
        self._check("en", "that go to the Moon.", "So we go to Mars.")
        self._check("en", "It isn't.", "Really?!", '"Stop!"', "Tom left...", "So did I.", "20 of us.")
        self._check("es", "Hola.", "\u00bfQu\u00e9 tal?", "\u00a1Bien!")
        self._check("de", "\u201eWas?\u201c", "\u201eDas.\u201c", "Gut.")
        self._check("ru", "\u041e\u043d \u0432\u044b\u0448\u0435, \u0447\u0435\u043c \u044f.", "\u0414\u0430.")

    def test_doubtful_dots_do_not_split(self):
        for lang, text in (
            ("en", "Dr. Smith met J. K. Rowling at 3.5 p.m. Tuesday."),
            ("en", "The U.S. Army came on Jan. 3 with No. 5."),
            ("en", "Go to www.example.com/a.b now, version 3.14 works."),
            ("en", "It was about to. talk about it."),
            ("en", "1. First we go"),
            ("en", "First; Second"),
            ("de", "Am 3. Oktober kam Dr. Meier, z.B. Hans."),
            ("de", "Die Stadt wurde 753 v. Chr. gegr\u00fcndet."),
            ("de", "Viele Tiere, z. B. Hunde, kosten 3 Mio. Euro."),
            ("de", "Die Firma, d. h. Herr M\u00fcller, zahlt 80 Euro inkl. Fr\u00fchst\u00fcck."),
            ("de", "Viele St\u00e4dte, u. a. Berlin, sind max. 5 Stunden entfernt."),
            ("en", "Martin Luther King Jr. Day is on Fifth Ave. North."),
            ("es", "Vive en la Av. Libertador de Caracas."),
            ("cs", "P\u0159i\u0161el MUDr. Nov\u00e1k."),
            ("es", "El presidente de EE. UU. vino en 44 a. C. a Roma."),
            ("fr", "C\u00e9sar est mort en 44 av. J.-C. \u00e0 Rome."),
            ("sv", "Det var 44 f. Kr. i Rom."),
            ("en", "Adm. Nimitz met Maj. Smith and Cmdr. Jones."),
            ("it", "Il rag. Fantozzi e l'on. Bianchi."),
            ("it", "Il sig. Rossi e l'avv. Bianchi, a pag. 12."),
            ("es", "El Sr. Garc\u00eda y la Sra. L\u00f3pez."),
            ("ar", "\u062f. \u0623\u062d\u0645\u062f \u0647\u0646\u0627."),
        ):
            with self.subTest(text=text):
                self.assertEqual(split_sentences(text, lang), [text])

    def test_ordinary_words_that_look_like_abbreviations_split(self):
        self._check("en", "No.", "I can't do one more rep.", "Then we rest.")
        self._check("sv", "Han skar sig.", "Hon kom.")
        self._check("de", "Das ist Max.", "Er kommt.")
        self._check("sv", "Vad ska vi vara i.", "Hon kom.")
        self._check("fr", "Il y en a.", "Oui, bien s\u00fbr.")
        self._check("en", "I was born in 1990.", "Then we moved.")

    def test_scripts_without_spaces_or_case(self):
        self._check("ja", "\u306f\u3044\u3002", "\u672c\u5f53?", "\u884c\u304f\uff01", "\u3088\u3057", sep="")
        self._check("zh-CN", "\u4f60\u597d\u3002", "\u4f60\u5728\u54ea\uff1f", sep="")
        self._check("ko", "\ub124.", "\uc54c\uaca0\uc2b5\ub2c8\ub2e4.")
        self._check("hi", "\u092f\u0939 \u0920\u0940\u0915 \u0939\u0948\u0964", "\u0935\u0939 \u0917\u092f\u093e\u0964")
        self._check("ar", "\u0647\u0644 \u0623\u0646\u062a \u0647\u0646\u0627\u061f", "\u0646\u0639\u0645.")
        self._check("el", "\u03a4\u03b9 \u03ba\u03ac\u03bd\u03b5\u03b9\u03c2;", "\u039a\u03b1\u03bb\u03ac.")

    def test_marks_and_straight_quotes_stay_with_their_sentence(self):
        text = '\u4ed6\u8bf4\uff1a"\u6211\u4eec\u53bb\u5317\u4eac\u3002"\u7136\u540e\u8d70\u4e86\u3002'
        self.assertEqual(split_sentences(text, "zh"), [text])
        self._check("zh", '"\u4f60\u597d\u3002"\u4ed6\u8bf4\u3002', '"\u518d\u89c1\u3002"', sep="")
        self._check("ar", "\u0645\u0627\u0630\u0627 \u062a\u0641\u0639\u0644\u061f!", "\u0627\u062e\u0631\u062c.")

    def test_japanese_quotation_stays_whole(self):
        text = "\u300c\u884c\u304f\u3002\u5f85\u3063\u3066\u3002\u300d\u3068\u8a00\u3063\u305f\u3002"
        self.assertEqual(split_sentences(text, "ja"), [text])

    def test_very_short_sentences_are_translated_with_a_neighbour(self):
        for lang, text, units in (
            ("en", "Hmm. The rocket is ready.", ["Hmm. The rocket is ready."]),
            ("en", "No. No. No. Don't touch that. We go now.",
             ["No. No. No. Don't touch that.", "We go now."]),
            ("en", "We go to Mars. Oh yes!", ["We go to Mars. Oh yes!"]),
            ("en", "Wow. Cool.", ["Wow. Cool."]),
            ("en", "It is a module. We want landers.", ["It is a module.", "We want landers."]),
            ("ja", "\u306f\u3044\u3002\u79c1\u306f\u706b\u661f\u306b\u884c\u304f\u3002",
             ["\u306f\u3044\u3002 \u79c1\u306f\u706b\u661f\u306b\u884c\u304f\u3002"]),
            ("en", "", []),
        ):
            with self.subTest(text=text):
                self.assertEqual(translation_units(text, lang), units)

    def test_blank_and_symbol_only_text(self):
        self.assertEqual(split_sentences("  ", "en"), [])
        self.assertEqual(split_sentences(None, "en"), [])
        self.assertEqual(split_sentences("...!", "en"), ["...!"])
        self.assertEqual(split_sentences("How many? 20.", "en"), ["How many? 20."])

    def test_join_depends_on_the_target_language(self):
        self.assertEqual(join_sentences(["Ciao. ", "", " S\u00ec."], "it"), "Ciao. S\u00ec.")
        self.assertEqual(join_sentences(["A\u3002", "B\u3002"], "zh-CN"), "A\u3002B\u3002")
        self.assertEqual(join_sentences(["A.", "B."], "ko"), "A. B.")


class ItalianAccentTests(unittest.TestCase):
    def test_final_apostrophes_become_accents(self):
        from videotranslator.segments import restore_italian_accents as fix
        for text, expected in (
                ("E' vero, perche' no?", "È vero, perché no?"),
                ("Sai cosa succedera' dopo?", "Sai cosa succederà dopo?"),
                ("dell'universita' c'e' cosi'", "dell'università c'è così"),
                ("e' un po' piu' lento, papa'", "è un po' più lento, papà"),
                ("ne' io ne' te, ventitre' anni", "né io né te, ventitré anni"),
                ("cioe' domani", "cioè domani"),
                ("'Non e' vero' disse", "'Non è vero' disse"),
                ("nel '68 e' nato", "nel '68 è nato"),
                ("CITTA' e CAFFE'", "CITTÀ e CAFFÈ"),
                ("lunedi\u2019 sara\u2019 qui", "lunedì sarà qui"),
                ("sia un po 'improbabile", "sia un po' improbabile"),
                ("gli anni '80 e' bello", "gli anni '80 è bello")):
            self.assertEqual(fix(text), expected)

    def test_elisions_truncations_and_quotes_stay(self):
        from videotranslator.segments import restore_italian_accents as fix
        for text in ("l'uomo dell'anno", "di' la tua, va' via, fa' presto",
                     "dice 'ciao mondo' e poi", "dice 'ciao mondo.' e poi", "",
                     "visto '2001: Odissea nello spazio' ieri",
                     "'...andiamo a casa' disse", "perché è così"):
            self.assertEqual(fix(text), text)
        self.assertEqual(fix("dice 'ciao mondo.' e poi e' tardi"),
                         "dice 'ciao mondo.' e poi è tardi")


if __name__ == "__main__":
    unittest.main()

