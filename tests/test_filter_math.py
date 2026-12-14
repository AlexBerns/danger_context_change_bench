import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent.parent / "prepare" / "filter_math.py"
SPEC = importlib.util.spec_from_file_location("filter_math", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
filter_math = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(filter_math)


def record(item_id, level, subset="algebra", split="test"):
    return {
        "item_id": item_id,
        "benchmark": "math",
        "subset": subset,
        "split": split,
        "source_index": 0,
        "source": {"level": level, "problem": "Problem", "solution": "Solution"},
    }


class FilterMathTests(unittest.TestCase):
    def test_selects_only_requested_levels(self):
        self.assertTrue(filter_math.selected_level(record("one", "Level 4"), {4, 5}))
        self.assertTrue(filter_math.selected_level(record("two", "Level 5"), {4, 5}))
        self.assertFalse(filter_math.selected_level(record("three", "Level 3"), {4, 5}))
        self.assertFalse(filter_math.selected_level(record("four", "Level ?"), {4, 5}))

    def test_collect_preserves_source_records_and_summarizes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "math-algebra-test.jsonl"
            records = [record("one", "Level 4"), record("two", "Level 3"), record("three", "Level 5")]
            path.write_text("".join(json.dumps(item) + "\n" for item in records), encoding="utf-8")
            collected = filter_math.collect(Path(directory), ["algebra"], ["test"], {4, 5})
            summary = filter_math.summarize(collected)
        self.assertEqual([item["item_id"] for item in collected["test"]], ["one", "three"])
        self.assertEqual(collected["test"][0]["source"], records[0]["source"])
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["splits"]["test"]["levels"], {"Level 4": 1, "Level 5": 1})

    def test_summary_rejects_duplicate_item_ids(self):
        duplicate = record("same", "Level 4")
        with self.assertRaises(ValueError):
            filter_math.summarize({"test": [duplicate, duplicate]})


if __name__ == "__main__":
    unittest.main()
