import copy
import json
from pathlib import Path
import unittest

from part_a import analyze_tickets, clean_tickets


DATA = Path(__file__).resolve().parents[1] / "data" / "tickets.json"


class TicketAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(DATA.read_text(encoding="utf-8"))

    def test_supplied_data_counts_and_times(self):
        result = analyze_tickets(self.raw)
        stats = result["statistics"]
        self.assertEqual(result["cleaning_report"]["duplicates_removed"], 1)
        self.assertEqual(result["cleaning_report"]["unique_tickets"], 4)
        self.assertEqual(result["cleaning_report"]["missing_fields"], [
            {"ticket_id": "T4", "field": "issue"}
        ])
        self.assertEqual(stats["per_product"], {
            "CloudSync": {"open": 1, "resolved": 1, "valid_resolution_count": 1,
                          "average_resolution_hours": 5.0},
            "InvoicePro": {"open": 1, "resolved": 1, "valid_resolution_count": 1,
                           "average_resolution_hours": 22.0},
        })
        self.assertEqual(stats["overall_average_resolution_hours"], 13.5)
        self.assertEqual(stats["resolution_time_errors"], [])

    def test_missing_issue_is_preserved_as_none_and_input_is_not_mutated(self):
        before = copy.deepcopy(self.raw)
        result = analyze_tickets(self.raw)
        t4 = next(t for t in result["cleaned_tickets"] if t["ticket_id"] == "T4")
        self.assertIsNone(t4["issue"])
        self.assertEqual(self.raw, before)

    def test_empty_input_has_no_average(self):
        stats = analyze_tickets([])["statistics"]
        self.assertEqual(stats["per_product"], {})
        self.assertIsNone(stats["overall_average_resolution_hours"])

    def test_open_only_product_has_no_average(self):
        stats = analyze_tickets([self.raw[1]])["statistics"]
        group = stats["per_product"]["CloudSync"]
        self.assertEqual(group["open"], 1)
        self.assertEqual(group["resolved"], 0)
        self.assertIsNone(group["average_resolution_hours"])

    def test_average_weights_tickets_not_products(self):
        extra = dict(self.raw[0], ticket_id="T5", resolved_at="2026-09-01T10:00:00")
        stats = analyze_tickets(self.raw + [extra])["statistics"]
        self.assertEqual(stats["per_product"]["CloudSync"]["average_resolution_hours"], 3)
        self.assertAlmostEqual(stats["overall_average_resolution_hours"], 28 / 3)

    def test_conflicting_duplicates_fail_without_guessing_latest(self):
        conflicting = dict(self.raw[0], status="open", resolved_at=None)
        with self.assertRaisesRegex(ValueError, "Conflicting records"):
            clean_tickets([self.raw[0], conflicting])

    def test_missing_required_fields_and_invalid_status_fail(self):
        for field in ("ticket_id", "product", "status"):
            row = dict(self.raw[0])
            del row[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                clean_tickets([row])
        with self.assertRaisesRegex(ValueError, "unsupported status"):
            clean_tickets([dict(self.raw[0], status="pending")])

    def test_invalid_durations_are_reported_but_resolved_count_is_retained(self):
        for fields in (
            {"resolved_at": None},
            {"created_at": "not-a-date"},
            {"resolved_at": "2026-08-31T14:00:00"},
            {"resolved_at": "2026-09-01T14:00:00+00:00"},
        ):
            with self.subTest(fields=fields):
                stats = analyze_tickets([dict(self.raw[0], **fields)])["statistics"]
                group = stats["per_product"]["CloudSync"]
                self.assertEqual(group["resolved"], 1)
                self.assertEqual(group["valid_resolution_count"], 0)
                self.assertIsNone(group["average_resolution_hours"])
                self.assertEqual(len(stats["resolution_time_errors"]), 1)

    def test_zero_duration_and_timezone_offsets(self):
        for fields, expected in (
            ({"resolved_at": "2026-09-01T09:00:00"}, 0),
            ({"created_at": "2026-09-01T09:00:00+05:30",
              "resolved_at": "2026-09-01T05:00:00+00:00"}, 1.5),
        ):
            with self.subTest(fields=fields):
                stats = analyze_tickets([dict(self.raw[0], **fields)])["statistics"]
                self.assertEqual(stats["overall_average_resolution_hours"], expected)

    def test_whitespace_status_and_missing_key_normalization(self):
        row = dict(self.raw[4], status=" OPEN ", issue="   ", product=" InvoicePro ")
        del row["customer"]
        cleaned, report = clean_tickets([row])
        self.assertEqual(cleaned[0]["status"], "open")
        self.assertEqual(cleaned[0]["product"], "InvoicePro")
        self.assertIsNone(cleaned[0]["customer"])
        self.assertIsNone(cleaned[0]["issue"])
        self.assertEqual(len(report["missing_fields"]), 2)

    def test_invalid_input_shapes_and_field_types(self):
        for value in ({}, None, [42], [dict(self.raw[0], product=123)]):
            with self.subTest(value=value), self.assertRaises(ValueError):
                clean_tickets(value)


if __name__ == "__main__":
    unittest.main()
