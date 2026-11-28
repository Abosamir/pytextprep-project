import unittest

from pytextprep import Pipeline
from pytextprep.exceptions import UnknownStepError, InvalidStepParamsError
from pytextprep.registry import available_steps, get_step


class TestPipeline(unittest.TestCase):

    # build time errors
    def test_unknown_step(self):
        with self.assertRaises(UnknownStepError):
            Pipeline([("remove_url", {})])

    def test_unknown_step_suggestion(self):
        with self.assertRaises(UnknownStepError) as e:
            Pipeline([("remove_url", {})])
        self.assertIn("remove_urls", str(e.exception))

    def test_unknown_param(self):
        with self.assertRaises(InvalidStepParamsError):
            Pipeline([("remove_punctuation", {"keep_emoji": False})])

    def test_good_param_is_accepted(self):
        pipe = Pipeline([("remove_urls", {"replace_with": "<URL>"})])
        self.assertEqual(pipe.steps, [("remove_urls", {"replace_with": "<URL>"})])

    # transform
    def test_empty_pipeline(self):
        result = Pipeline([]).transform("  Hi  ")
        self.assertEqual(result, "  Hi  ")

    def test_empty_string(self):
        pipe = Pipeline([("remove_urls", {}), ("lowercase", {})])
        self.assertEqual(pipe.transform(""), "")

    def test_order_matters(self):
        lower_first = Pipeline([("lowercase", {}), ("expand_contractions", {})])
        expand_first = Pipeline([("expand_contractions", {}), ("lowercase", {})])
        self.assertEqual(lower_first.transform("DON'T"), "do not")
        self.assertEqual(expand_first.transform("DON'T"), "don't")

    def test_return_tokens(self):
        pipe = Pipeline([("lowercase", {})])
        result = pipe.transform("Hello World", return_tokens=True)
        self.assertEqual(result, ["hello", "world"])

    def test_called_twice_gives_same_result(self):
        pipe = Pipeline([("lowercase", {}), ("expand_contractions", {})])
        self.assertEqual(pipe.transform("DON'T"), pipe.transform("DON'T"))

    # batch
    def test_batch_keeps_order(self):
        pipe = Pipeline([("lowercase", {})])
        self.assertEqual(pipe.transform_batch(["A", "", "B"]), ["a", "", "b"])

    def test_batch_not_str(self):
        with self.assertRaises(TypeError):
            Pipeline([("lowercase", {})]).transform_batch(["ok", 42])

    def test_repr(self):
        text = repr(Pipeline([("lowercase", {})]))
        self.assertIn("Pipeline", text)
        self.assertIn("lowercase", text)

    # registry
    def test_get_step(self):
        self.assertEqual(get_step("lowercase")("ABC"), "abc")

    def test_every_step_handles_empty_string(self):
        for name in available_steps():
            self.assertEqual(get_step(name)(""), "")

    # the pipeline from the project brief, without lemmatize
    def test_brief_example(self):
        pipe = Pipeline([
            ("remove_urls", {}),
            ("expand_contractions", {}),
            ("remove_punctuation", {"keep_emojis": False}),
            ("remove_stopwords", {"custom_words": ["check"]}),
            ("lowercase", {}),
        ])
        result = pipe.transform("I don't like spam emails! Visit https://test.com right NOW.")
        self.assertEqual(result, "not like spam emails visit right")


if __name__ == "__main__":
    unittest.main()