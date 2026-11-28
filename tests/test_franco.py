import pathlib
import unittest

from pytextprep import Pipeline, arabic_to_franco, franco_to_arabic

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
        self.assertEqual(franco_to_arabic("nemshi"), "نمشي")

    def test_article_written_separately(self):
        self.assertEqual(franco_to_arabic("el shoghl"), "الشغل")

    def test_article_written_joined(self):
        self.assertEqual(franco_to_arabic("elshoghl"), "الشغل")

    def test_sentence(self):
        self.assertEqual(franco_to_arabic("el shoghl da 7elw awi"),
                        "الشغل ده حلو اوي")

    def test_long_vowel_policy_differs(self):
        self.assertNotEqual(franco_to_arabic("manga", vowels="long"),
                            franco_to_arabic("manga", vowels="short"))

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


class TestArabicToFranco(unittest.TestCase):

    def test_basic(self):
        self.assertEqual(arabic_to_franco("ازيك"), "azyk")

    def test_digit_letters(self):
        self.assertEqual(arabic_to_franco("عم"), "3m")
        self.assertEqual(arabic_to_franco("حلو"), "7lw")

    def test_digraphs(self):
        self.assertEqual(arabic_to_franco("شغل"), "shghl")
        self.assertEqual(arabic_to_franco("خير"), "khyr")

    def test_latin_text_untouched(self):
        self.assertEqual(arabic_to_franco("hello"), "hello")

    def test_conversion_is_lossy(self):
        # saad and seen both become s, so the round trip cannot recover which
        self.assertEqual(arabic_to_franco("صح"), arabic_to_franco("سح"))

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
        pairs = load_gold()
        short = sum(franco_to_arabic(f) == a for f, a in pairs)
        long = sum(franco_to_arabic(f, vowels="long") == a for f, a in pairs)
        self.assertGreater(short, long)


if __name__ == "__main__":
    unittest.main()
