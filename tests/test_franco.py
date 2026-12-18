import pathlib
import unittest

from pytextprep import (Pipeline, arabic_to_franco, franco_to_arabic,
                        suggest_franco)
from pytextprep.steps.franco import ARABIC_WORDS, FRANCO_WORDS

GOLD = pathlib.Path(__file__).parent / "data" / "franco_gold.tsv"


def load_gold():
    pairs = []
    for line in GOLD.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            franco, arabic = line.split("\t")
            pairs.append((franco, arabic))
    return pairs


class TestFrancoToArabic(unittest.TestCase):

    def test_lexicon_hit(self):
        self.assertEqual(franco_to_arabic("ezzayak"), "إزيك")

    def test_spelling_variants_reach_the_same_word(self):
        for variant in ("ezayak", "izayak", "izzayak"):
            self.assertEqual(franco_to_arabic(variant), "إزيك")

    def test_case_insensitive(self):
        self.assertEqual(franco_to_arabic("Ezzayak"), franco_to_arabic("ezzayak"))

    def test_digits_are_letters(self):
        self.assertEqual(franco_to_arabic("3am"), "عم")
        self.assertEqual(franco_to_arabic("7elw"), "حلو")

    def test_fallback_for_unknown_word(self):
        # not in the lexicon, so this is transliterated character by character
        self.assertEqual(franco_to_arabic("nekteb"), "نكتب")

    def test_article_written_separately(self):
        self.assertEqual(franco_to_arabic("el shoghl"), "الشغل")

    def test_article_written_joined(self):
        self.assertEqual(franco_to_arabic("elshoghl"), "الشغل")

    def test_sentence(self):
        self.assertEqual(franco_to_arabic("el shoghl da 7elw awi"),
                        "الشغل ده حلو اوي")

    def test_long_vowel_policy_differs(self):
        self.assertNotEqual(franco_to_arabic("nekteb", vowels="long"),
                            franco_to_arabic("nekteb", vowels="short"))

    def test_bad_vowel_policy(self):
        with self.assertRaises(ValueError):
            franco_to_arabic("test", vowels="medium")

    def test_custom_lexicon(self):
        result = franco_to_arabic("abcd", lexicon={"abcd": "كلمة"})
        self.assertEqual(result, "كلمة")

    def test_custom_table(self):
        # a Gulf writer uses 9 for saad, so they pass their own table
        result = franco_to_arabic("9", table={"9": "ص"})
        self.assertEqual(result, "ص")

    def test_empty_string(self):
        self.assertEqual(franco_to_arabic(""), "")

    def test_not_str(self):
        with self.assertRaises(TypeError):
            franco_to_arabic(42)


class TestStretchedWords(unittest.TestCase):

    def test_stretched_vowel(self):
        self.assertEqual(franco_to_arabic("hamooooooooot"), "هموت")

    def test_stretched_vowel_in_a_verb(self):
        self.assertEqual(franco_to_arabic("bthazeeeeeery"), "بتهزري")

    def test_stretched_consonant(self):
        self.assertEqual(franco_to_arabic("7elwwwww"), "حلو")

    def test_several_stretches_in_a_sentence(self):
        self.assertEqual(franco_to_arabic("ana hamooooot mn el 7arrrrr"),
                        "انا هموت من الحر")

    def test_stretched_with_article(self):
        self.assertEqual(franco_to_arabic("elshoghlll"), "الشغل")

    def test_double_letter_is_not_a_stretch(self):
        self.assertEqual(franco_to_arabic("ezzayak"), "إزيك")

    def test_unknown_stretched_word_is_shrunk_before_transliterating(self):
        self.assertEqual(franco_to_arabic("nektebbbbb", correct=False),
                        franco_to_arabic("nekteb", correct=False))

    def test_laughter(self):
        for laugh in ("haha", "hahahaha", "hhhhhh", "ahahah"):
            self.assertEqual(franco_to_arabic(laugh), "ههههه")


class TestSpellingCorrection(unittest.TestCase):

    def test_missing_vowel_is_corrected(self):
        self.assertEqual(franco_to_arabic("shokrn"), "شكرا")

    def test_correction_inside_a_sentence(self):
        self.assertEqual(franco_to_arabic("mesh fahm"), "مش فاهم")

    def test_correction_with_article(self):
        self.assertEqual(franco_to_arabic("el shoghol"), "الشغل")

    def test_correction_can_be_turned_off(self):
        self.assertNotEqual(franco_to_arabic("shokrn", correct=False), "شكرا")

    def test_added_consonant_is_not_corrected(self):
        # nekteb is ekteb with a verb prefix, a different word, not a typo
        self.assertEqual(franco_to_arabic("nekteb"), "نكتب")

    def test_short_words_are_not_corrected(self):
        self.assertEqual(franco_to_arabic("zbt"), "زبت")

    def test_suggest_first_is_most_likely(self):
        self.assertEqual(suggest_franco("shokrn")[0], ("shokran", "شكرا"))
        self.assertEqual(suggest_franco("mabrok")[0][1], "مبروك")

    def test_suggest_known_word(self):
        self.assertEqual(suggest_franco("keda"), [("keda", "كده")])

    def test_suggest_stretched_word(self):
        self.assertEqual(suggest_franco("shokraaaaan")[0][1], "شكرا")

    def test_suggest_one_entry_per_arabic_word(self):
        arabic = [a for _, a in suggest_franco("kwis", n=10)]
        self.assertEqual(len(arabic), len(set(arabic)))

    def test_suggest_respects_n(self):
        self.assertLessEqual(len(suggest_franco("hamoot", n=2)), 2)

    def test_suggest_nothing_close(self):
        self.assertEqual(suggest_franco("xqxqxqxq"), [])

    def test_suggest_custom_lexicon(self):
        self.assertEqual(suggest_franco("kelma", lexicon={"kalma": "كلمة"}),
                        [("kalma", "كلمة")])

    def test_suggest_not_str(self):
        with self.assertRaises(TypeError):
            suggest_franco(None)


class TestArabicToFranco(unittest.TestCase):

    def test_basic(self):
        self.assertEqual(arabic_to_franco("ازيك"), "ezzayak")

    def test_character_map_only(self):
        self.assertEqual(arabic_to_franco("ازيك", lexicon={}), "azyk")

    def test_unknown_word_uses_character_map(self):
        self.assertEqual(arabic_to_franco("زبط"), "zbt")

    def test_digit_letters(self):
        self.assertEqual(arabic_to_franco("عم", lexicon={}), "3m")
        self.assertEqual(arabic_to_franco("حلو", lexicon={}), "7lw")
        self.assertEqual(arabic_to_franco("حلو"), "7elw")

    def test_digraphs(self):
        self.assertEqual(arabic_to_franco("شغل", lexicon={}), "shghl")
        self.assertEqual(arabic_to_franco("خير", lexicon={}), "khyr")

    def test_letter_forms_are_folded(self):
        self.assertEqual(arabic_to_franco("قهوه"), arabic_to_franco("قهوة"))

    def test_ala_and_ali_stay_apart(self):
        self.assertEqual(arabic_to_franco("على"), "3ala")
        self.assertEqual(arabic_to_franco("علي"), "ali")

    def test_prefixes(self):
        self.assertEqual(arabic_to_franco("البيت"), "elbeit")
        self.assertEqual(arabic_to_franco("وانا"), "wana")
        self.assertEqual(arabic_to_franco("بالعربي"), "bel3araby")

    def test_tashkeel_and_stretching_removed(self):
        self.assertEqual(arabic_to_franco("حَلْوووووو"), "7elw")
        self.assertEqual(arabic_to_franco("حلـــو"), "7elw")

    def test_every_word_round_trips(self):
        for arabic, franco in ARABIC_WORDS.items():
            self.assertEqual(FRANCO_WORDS.get(franco), arabic, franco)
            if " " in arabic:
                # "ان شاء الله" is one franco word but three Arabic ones, and
                # arabic_to_franco works one Arabic word at a time
                continue
            self.assertEqual(franco_to_arabic(arabic_to_franco(arabic)),
                            arabic, arabic)

    def test_latin_text_untouched(self):
        self.assertEqual(arabic_to_franco("hello"), "hello")

    def test_conversion_is_lossy(self):
        # saad and seen both become s, so the round trip cannot recover which
        self.assertEqual(arabic_to_franco("صح", lexicon={}),
                        arabic_to_franco("سح", lexicon={}))

    def test_empty_string(self):
        self.assertEqual(arabic_to_franco(""), "")

    def test_not_str(self):
        with self.assertRaises(TypeError):
            arabic_to_franco(None)


class TestInPipeline(unittest.TestCase):

    def test_franco_then_normalize(self):
        pipe = Pipeline([("franco_to_arabic", {}), ("normalize_arabic", {})])
        self.assertEqual(pipe.transform("ezzayak ya 3am"), "ازيك يا عم")

    def test_steps_are_registered(self):
        Pipeline([("franco_to_arabic", {"vowels": "long"}),
                    ("arabic_to_franco", {})])


class TestAccuracy(unittest.TestCase):
    """Measured on the hand written evaluation set, not on hand picked cases."""

    def test_exact_match_accuracy(self):
        pairs = load_gold()
        hits = sum(franco_to_arabic(f) == a for f, a in pairs)
        accuracy = hits / len(pairs)
        self.assertGreaterEqual(accuracy, 0.80,
                                f"exact match fell to {accuracy:.0%}")

    def test_token_accuracy(self):
        correct = total = 0
        for franco, arabic in load_gold():
            got, want = franco_to_arabic(franco).split(), arabic.split()
            for i in range(min(len(got), len(want))):
                total += 1
                correct += got[i] == want[i]
        self.assertGreaterEqual(correct / total, 0.85)

    def test_short_policy_beats_long(self):
        # the lexicon now covers most of the gold set, so compare the
        # policies on raw transliteration, where the policy decides
        pairs = load_gold()
        raw = {"lexicon": {}, "correct": False}
        short = sum(franco_to_arabic(f, **raw) == a for f, a in pairs)
        long = sum(franco_to_arabic(f, vowels="long", **raw) == a
                for f, a in pairs)
        self.assertGreater(short, long)


if __name__ == "__main__":
    unittest.main()
