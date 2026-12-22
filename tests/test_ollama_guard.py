"""Answers that are not a translation: leaked reasoning, untranslated source."""

import unittest

from videotranslator.ollama_guard import (
    REASONING, UNTRANSLATED, WRONG_SCRIPT, translation_problem,
)
from videotranslator.ui_strings import UI_STRINGS

# "I don't know what you want, but this is not my house." in the 26 targets.
SENTENCES = {
    "ar": "لا أعرف ماذا تريد، لكن هذا ليس بيتي.",
    "cs": "Nevím, co chceš, ale toto není můj dům a já ho nechci.",
    "da": "Jeg ved ikke, hvad du vil have, men det er ikke mit hus.",
    "de": "Ich weiß nicht, was du willst, aber das ist nicht mein Haus.",
    "el": "Δεν ξέρω τι θέλεις, αλλά αυτό δεν είναι το σπίτι μου.",
    "en": "I do not know what you want, but this is not my house.",
    "es": "No sé qué quieres, pero esta no es mi casa.",
    "fi": "En tiedä mitä sinä haluat, mutta tämä ei ole minun taloni.",
    "fr": "Je ne sais pas ce que tu veux, mais ce n'est pas ma maison.",
    "hi": "मुझे नहीं पता तुम क्या चाहते हो, लेकिन यह मेरा घर नहीं है।",
    "hu": "Nem tudom, mit akarsz, de ez nem az én házam.",
    "id": "Saya tidak tahu apa yang kamu mau, tapi ini bukan rumah saya.",
    "it": "Non so che cosa vuoi, ma questa non è la mia casa.",
    "ja": "あなたが何を望んでいるのか分かりませんが、ここは私の家ではありません。",
    "ko": "당신이 무엇을 원하는지 모르지만 여기는 제 집이 아닙니다.",
    "nl": "Ik weet niet wat je wilt, maar dit is niet mijn huis.",
    "no": "Jeg vet ikke hva du vil ha, men det er ikke mitt hus.",
    "pl": "Nie wiem, co ty chcesz, ale to nie jest mój dom.",
    "pt": "Não sei o que você quer, mas esta não é a minha casa.",
    "ro": "Nu știu ce vrei, dar aceasta nu este casa mea.",
    "ru": "Я не знаю, что ты хочешь, но это не мой дом.",
    "sv": "Jag vet inte vad du vill ha, men det är inte mitt hus.",
    "tr": "Ne istediğini bilmiyorum ama bu benim evim değil.",
    "uk": "Я не знаю, що ти хочеш, але це не мій дім.",
    "vi": "Tôi không biết bạn muốn gì, nhưng đây không phải là nhà của tôi.",
    "zh-CN": "我不知道你想要什么，但这不是我的房子。",
}

# What qwen3:4b really returned as Italian dubbing lines.
LEAKS = (
    "Okay, the user is asking me to rewrite an Italian translation to be shorter for an audio slot.",
    "We are given a previous translation of 313 characters which is too long for the audio slot.",
    "Okay, let me tackle this dubbing translation request. The user wants a professional Italian "
    "dubbing translation that's concise, around 8.8 seconds when spoken",
    "Okay, let's tackle this translation request. So, the user wants me to translate the sentence.",
)

SAME_IN_EVERY_LANGUAGE = (
    "Barack Obama, Angela Merkel", "OK.", "No.", "1984", "3, 2, 1... Go!",
    "The Lord of the Rings: The Return of the King", "Gone with the Wind",
    "Harry Potter and the Goblet of Fire", "New York, Los Angeles, San Francisco",
    "Microsoft Windows 11 Pro", "iPhone 15 Pro Max", "Ctrl+C, Ctrl+V", "Pizza, pasta, mozzarella",
    "https://example.com/how-to-do-it", "Mamma mia!", "La la la la la", "Ha ha ha!",
    "α + β = γ", "E = mc²",
)


class TranslationProblemTests(unittest.TestCase):
    def test_the_table_covers_every_target_language(self):
        self.assertEqual({c.split("-")[0] for c in UI_STRINGS},
                         {c.split("-")[0] for c in SENTENCES})

    def test_a_good_translation_passes_for_every_pair(self):
        for src, source_text in SENTENCES.items():
            for tgt, output in SENTENCES.items():
                for declared in (src, "auto"):
                    with self.subTest(src=declared, real=src, tgt=tgt):
                        self.assertIsNone(
                            translation_problem(output, source_text, declared, tgt))

    def test_a_copy_of_the_source_is_caught_for_every_pair(self):
        for src, text in SENTENCES.items():
            for tgt in SENTENCES:
                if src == tgt or {src, tgt} == {"da", "no"}:
                    continue
                with self.subTest(src=src, tgt=tgt):
                    self.assertEqual(translation_problem(text, text, src, tgt), UNTRANSLATED)

    def test_a_copy_without_function_words_is_caught(self):
        for text in ("Water boils at one hundred degrees.",
                     "Scientists discovered several new species near Madagascar."):
            for tgt in ("it", "ja", "ar"):
                with self.subTest(text=text, tgt=tgt):
                    self.assertEqual(translation_problem(text, text, "en", tgt), UNTRANSLATED)

    def test_the_first_sentence_of_the_source_is_caught(self):
        # What qwen3:1.7b really returned.
        source = ("Stuff it into you, his belly counseled him. After early nightfall "
                  "the yellow lamps would light up.")
        self.assertEqual(translation_problem(
            "Stuff it into you, his belly counseled him.", source, "en", "it"), UNTRANSLATED)

    def test_a_copied_short_line_is_caught(self):
        for text, src in (("Where are you going?", "en"), ("What do you want?", "en"),
                          ("Die Katze schläft im Garten.", "de"), ("Dove stai andando?", "it"),
                          ("你去哪里？", "zh"), ("Куда ты идёшь?", "ru")):
            for tgt in ("fr", "es", "ar"):
                with self.subTest(text=text, tgt=tgt):
                    self.assertIsNotNone(translation_problem(text, text, src, tgt))

    def test_an_answer_in_another_script_is_caught(self):
        self.assertEqual(translation_problem(
            "你好，我的朋友。", "Hello, my friend.", "en", "it"), WRONG_SCRIPT)
        self.assertEqual(translation_problem(
            SENTENCES["zh-CN"], "Hello, how are you?", "en", "it"), WRONG_SCRIPT)
        self.assertEqual(translation_problem(
            SENTENCES["en"], SENTENCES["it"], "it", "ja"), WRONG_SCRIPT)

    def test_leaked_reasoning_is_caught_for_every_target(self):
        for leak in LEAKS:
            for tgt in SENTENCES:
                # A leak runs until the token budget ends: far longer than the line.
                text = leak + " So I have to count the characters." * 3 if tgt == "en" else leak
                with self.subTest(tgt=tgt, leak=leak[:30]):
                    self.assertEqual(
                        translation_problem(text, "Buonasera a tutti.", "it", tgt), REASONING)

    def test_reasoning_openings_are_caught_in_every_target_but_english(self):
        for leak in ("We are given an English text to translate to French.",
                     "Okay, so I need to translate the given English text into French.",
                     "Okay, let me check this. The French translation keeps the negation, so"):
            for tgt in ("it", "fr", "es", "de", "pt", "ja"):
                with self.subTest(tgt=tgt, leak=leak[:30]):
                    self.assertEqual(translation_problem(
                        leak, "I do not like this cake.", "en", tgt), REASONING)

    def test_an_acronym_or_name_in_latin_letters_passes(self):
        for output in ("NHK", "NASA", "iPhone 15"):
            with self.subTest(output=output):
                self.assertIsNone(translation_problem(output, "エヌエイチケー", "ja", "ru"))

    def test_lines_identical_in_both_languages_pass(self):
        for text in SAME_IN_EVERY_LANGUAGE:
            for src in ("en", "it", "ja", "auto"):
                for tgt in SENTENCES:
                    with self.subTest(text=text, src=src, tgt=tgt):
                        self.assertIsNone(translation_problem(text, text, src, tgt))

    def test_a_speaker_talking_about_users_or_translation_passes(self):
        # Chinese and Japanese lines are 2 to 4 times shorter than the English.
        for output, source, src in (
            ("Okay, the user wants to translate the page.",
             "Va bene, l'utente vuole tradurre la pagina.", "it"),
            ("Let me translate this sentence for you.", "让我把这句话翻译给大家听。", "zh"),
            ("We need to rewrite this function.", "我们需要重写这个函数。", "zh"),
            ("The user can enter the password here.", "用户可以在这里输入密码。", "zh"),
            ("The user clicks the button and the page opens.",
             "ユーザーがボタンを押すとページが開きます。", "ja"),
            ("First, the user needs to log in to the admin panel, open the permission settings, "
             "tick every option they are going to need, and then restart the service to apply it.",
             "首先用户要登录后台，打开权限设置，勾选所需选项，然后重启服务。", "zh"),
        ):
            with self.subTest(output=output):
                self.assertIsNone(translation_problem(output, source, src, "en"))

    def test_a_translation_that_quotes_the_source_language_passes(self):
        for output, source in (
            ("Ripetete dopo di me: this is my house.", "Repeat after me: this is my house."),
            ('In inglese diciamo "it is what it is".', 'In English we say "it is what it is".'),
            ("La canzone si chiama all you need is love.",
             "The song is called all you need is love."),
            ("Il presente: I am, you are, he is, she is.",
             "The present: I am, you are, he is, she is."),
            ("Let me love you è la mia canzone preferita.", "Let me love you is my favourite song."),
            ("In russo grazie si dice спасибо.", "In Russian thanks is спасибо."),
        ):
            with self.subTest(output=output):
                self.assertIsNone(translation_problem(output, source, "en", "it"))

    def test_same_language_empty_answer_and_summary_are_left_alone(self):
        self.assertIsNone(translation_problem(SENTENCES["en"], SENTENCES["en"], "en", "en"))
        self.assertIsNone(translation_problem("", "Hello.", "en", "it"))
        # The document summary has no source line and may be in English.
        self.assertIsNone(translation_problem("A talk about how the bees live.", "", "en", "ja"))


if __name__ == "__main__":
    unittest.main()
