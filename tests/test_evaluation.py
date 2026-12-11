import copy
import json
from pathlib import Path
import unittest

from part_b_evaluation import score_reviews


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "data" / "summary_reviews.json"
        self.reviews = json.loads(path.read_text(encoding="utf-8"))

    def test_documented_scores(self):
        result = score_reviews(self.reviews)
        self.assertEqual([r["score_out_of_5"] for r in result["reviews"]], [4, 3, 4.5])
        self.assertAlmostEqual(result["mean_score_out_of_5"], 3.8333)

    def test_annotations_are_not_modified(self):
        before = copy.deepcopy(self.reviews)
        score_reviews(self.reviews)
        self.assertEqual(self.reviews, before)

    def test_bad_credits_and_duplicate_reviews_are_rejected(self):
        for credit in (-1, 0.25, 2, True, "1"):
            review = copy.deepcopy(self.reviews[0])
            review["clarity"]["credit"] = credit
            with self.subTest(credit=credit), self.assertRaises(ValueError):
                score_reviews([review])
        with self.assertRaisesRegex(ValueError, "Duplicate review"):
            score_reviews([self.reviews[0], self.reviews[0]])

    def test_empty_review_list(self):
        self.assertIsNone(score_reviews([])["mean_score_out_of_5"])


if __name__ == "__main__":
    unittest.main()
