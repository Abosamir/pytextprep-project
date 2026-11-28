import unittest

from pytextprep.steps import arabic


class TestNormalizeArabic(unittest.TestCase):

    # the three examples from the project brief
    def test_removes_tashkeel(self):
        self.assertEqual(arabic.normalize_arabic("مُحَمَّدٌ"), "محمد")

    def test_folds_hamza_on_alef(self):
        self.assertEqual(arabic.normalize_arabic("أحمد"), "احمد")

    def test_removes_tatweel(self):
        self.assertEqual(arabic.normalize_arabic("كبيـــر"), "كبير")

    def test_all_three_alef_forms(self):
        self.assertEqual(arabic.normalize_arabic("آمن"), "امن")
        self.assertEqual(arabic.normalize_arabic("إيمان"), "ايمان")
        self.assertEqual(arabic.normalize_arabic("أمل"), "امل")

    # these are not alef and must survive
    def test_waw_and_yaa_hamza_are_kept(self):
        self.assertEqual(arabic.normalize_arabic("مؤمن"), "مؤمن")
        self.assertEqual(arabic.normalize_arabic("رئيس"), "رئيس")

    def test_alef_maksura_becomes_yaa(self):
        self.assertEqual(arabic.normalize_arabic("على"), "علي")

    def test_taa_marbuta_on_by_default(self):
        self.assertEqual(arabic.normalize_arabic("مدرسة"), "مدرسه")

    def test_taa_marbuta_can_be_turned_off(self):
        self.assertEqual(arabic.normalize_arabic("مدرسة", taa_marbuta=False), "مدرسة")

    def test_full_sentence(self):
        result = arabic.normalize_arabic("أَهْلاً بِكُم في الـــمـعهد")
        self.assertEqual(result, "اهلا بكم في المعهد")

    def test_latin_text_untouched(self):
        self.assertEqual(arabic.normalize_arabic("hello world"), "hello world")

    def test_empty_string(self):
        self.assertEqual(arabic.normalize_arabic(""), "")

    def test_not_str(self):
        with self.assertRaises(TypeError):
            arabic.normalize_arabic(None)


if __name__ == "__main__":
    unittest.main()