import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import estimator


class HeuristicTest(unittest.TestCase):
    def test_empty_text_costs_nothing(self):
        for name in estimator.model_names():
            self.assertEqual(estimator.estimate("", model=name).tokens, 0)

    def test_heuristic_v1_never_drops_below_word_count(self):
        self.assertGreaterEqual(estimator.heuristic_v1("a b c d e f g h"), 8)

    def test_heuristic_v1_rounds_up_by_four(self):
        self.assertEqual(estimator.heuristic_v1("abcde"), 2)
        self.assertEqual(estimator.heuristic_v1("abcd"), 1)

    def test_heuristic_v2_penalises_long_identifiers(self):
        self.assertGreater(
            estimator.heuristic_v2("very_long_identifier_name"),
            estimator.heuristic_v2("handler"),
        )

    def test_chars_model_counts_newlines(self):
        self.assertEqual(estimator.chars_model("hello\n"), 6)

    def test_unknown_model_is_rejected(self):
        with self.assertRaises(KeyError):
            estimator.resolve_model("gpt-9")

    def test_estimate_carries_metadata(self):
        est = estimator.estimate("hello world", model="heuristic-v1")
        self.assertEqual(est.words, 2)
        self.assertEqual(est.chars, 11)
        self.assertEqual(est.tokens, 3)
        self.assertEqual(est.as_dict()["model"], "heuristic-v1")

    def test_estimate_file_reads_from_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.txt"
            path.write_bytes(b"ok\xff\xfe")
            text = estimator.read_text(path)
            self.assertTrue(text.startswith("ok"))
            self.assertEqual(
                estimator.estimate_file(path, model="chars").tokens, len(text)
            )


if __name__ == "__main__":
    unittest.main()
