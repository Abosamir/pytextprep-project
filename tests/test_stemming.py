import unittest

from pytextprep.steps import stemming


class TestStem(unittest.TestCase):

    # the five examples from the project brief
    def test_brief_examples(self):
        cases = {
            "running": "run",
            "caresses": "caress",
            "ponies": "poni",
            "relational": "relat",
            "connected": "connect",
        }
        for word, expected in cases.items():
            self.assertEqual(stemming.stem(word), expected)

    def test_plural(self):
        self.assertEqual(stemming.stem("cats"), "cat")

    def test_double_s_is_kept(self):
        self.assertEqual(stemming.stem("caress"), "caress")

    def test_eed_needs_a_stem_before_it(self):
        self.assertEqual(stemming.stem("feed"), "feed")
        self.assertEqual(stemming.stem("agreed"), "agre")

    def test_short_words_untouched(self):
        self.assertEqual(stemming.stem("is"), "is")

    # str in, str out, so a whole text works
    def test_whole_text(self):
        self.assertEqual(stemming.stem("cats running"), "cat run")

    def test_rejoins_with_single_spaces(self):
        self.assertEqual(stemming.stem("  cats   running  "), "cat run")

    def test_empty_string(self):
        self.assertEqual(stemming.stem(""), "")

    def test_not_str(self):
        with self.assertRaises(TypeError):
            stemming.stem(42)


class TestMeasure(unittest.TestCase):

    def test_cv_pattern(self):
        self.assertEqual(stemming.cv_pattern("tree"), "cv")
        self.assertEqual(stemming.cv_pattern("trouble"), "cvcv")

    # the worked examples from Porter's paper
    def test_measure_counts_vc_pairs(self):
        self.assertEqual(stemming.measure("tree"), 0)
        self.assertEqual(stemming.measure("trouble"), 1)
        self.assertEqual(stemming.measure("troubles"), 2)


if __name__ == "__main__":
    unittest.main()