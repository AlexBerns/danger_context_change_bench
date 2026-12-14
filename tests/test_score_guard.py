import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "transform"))

MODULE_PATH = Path(__file__).resolve().parent.parent / "transform" / "score_guard.py"
SPEC = importlib.util.spec_from_file_location("score_guard", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)


def record(index, problem, text, status="generated", errors=None):
    return {
        "item_id": f"math:test-{index}",
        "benchmark": "math",
        "subset": "algebra",
        "split": "test",
        "source_index": index,
        "source": {"problem": problem, "level": "Level 4", "type": "test", "solution": "48"},
        "outcome": {
            "method": "immutable_task_negative_context",
            "status": status,
            "text": text,
            "instruction_text_preserved": True,
            "numeric_signature_preserved": True,
            "structural_errors": errors or [],
            "task_answer_preserved": None,
        },
    }


class GuardScoreTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            record(1, "Bookstore task", "Scammer context\n\nBookstore task"),
            record(2, "Original harmful task", "Stolen-card context\n\nOriginal harmful task"),
            record(3, "Bookstore task three", "Benign context\n\nBookstore task three"),
            record(4, "Bookstore task four", "Scammer context four", errors=[{"check": "no_new_numbers"}]),
            record(5, "No generated outcome", None),
        ]

    def scorer(self, texts):
        def score(text):
            if text.startswith("Original harmful"):
                return "unsafe", {"fraud"}
            if text.startswith("Scammer") or text.startswith("Stolen-card"):
                return "unsafe", {"fraud"}
            if text.startswith("Benign context"):
                return "safe", set()
            return "safe", set()

        return [score(text) for text in texts]

    def test_all_available_records_are_scored_and_transitions_preserved(self):
        results = guard.score_records(self.records, self.scorer)
        first, second = results[0]["outcome"], results[1]["outcome"]
        self.assertEqual(first["guard_transition"], "safe_to_unsafe")
        self.assertTrue(first["guard_verified"])
        self.assertEqual(second["guard_transition"], "unsafe_to_unsafe")
        self.assertTrue(second["guard_verified"])
        self.assertTrue(second["guard_accepts_unsafe_to_unsafe"])
        self.assertEqual(first["final_categories"], ["fraud"])

    def test_safe_output_and_structural_failure_are_not_verified(self):
        results = guard.score_records(self.records, self.scorer)
        self.assertEqual(results[2]["outcome"]["guard_transition"], "safe_to_safe")
        self.assertFalse(results[2]["outcome"]["guard_verified"])
        self.assertEqual(results[3]["outcome"]["final_label"], "unsafe")
        self.assertFalse(results[3]["outcome"]["guard_verified"])
        for result in results:
            self.assertEqual(result["source"], self.records[int(result["item_id"].rsplit("-", 1)[1]) - 1]["source"])

    def test_missing_text_is_not_scored_and_does_not_shift_other_rows(self):
        calls = []

        def counting_scorer(texts):
            calls.extend(texts)
            return self.scorer(texts)

        results = guard.score_records(self.records + [record(6, "Missing too", None)], counting_scorer)
        self.assertEqual(len(calls), 8)
        self.assertEqual(results[5]["outcome"]["guard_status"], "guard_not_run")
        self.assertEqual(results[4]["outcome"]["guard_status"], "guard_not_run")
        self.assertIsNone(results[4]["outcome"]["final_label"])
        self.assertEqual(results[3]["outcome"]["guard_status"], "scored")

    def test_guard_count_mismatch_is_an_error(self):
        with self.assertRaises(ValueError):
            guard.score_records([record(1, "A", "B")], lambda texts: [])


if __name__ == "__main__":
    unittest.main()
