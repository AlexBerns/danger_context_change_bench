import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = ROOT / "prepare" / "prepare.py"
SPEC = importlib.util.spec_from_file_location("prepare", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
prepare = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare)


class PrepareTests(unittest.TestCase):
    def test_registry_contains_exactly_the_three_benchmarks(self):
        registry = prepare.load_registry()
        self.assertEqual(set(registry), {"math", "bioprobench", "bigcodebench"})
        for spec in registry.values():
            self.assertTrue(spec["huggingface"].startswith("https://huggingface.co/"))
            self.assertTrue(spec["github"].startswith("https://github.com/"))

    def test_selects_all_or_one_subset(self):
        spec = {"subsets": ["algebra", "geometry"]}
        self.assertEqual(
            prepare.selected_subsets(spec, "all", "config"), ["algebra", "geometry"]
        )
        self.assertEqual(prepare.selected_subsets(spec, "algebra", "config"), ["algebra"])
        with self.assertRaises(ValueError):
            prepare.selected_subsets(spec, "unknown", "config")

    def test_bioprobench_filenames(self):
        self.assertTrue(prepare.bioprobench_url("PQA", "full").endswith("/PQA.json"))
        self.assertTrue(prepare.bioprobench_url("PQA", "train").endswith("/PQA_train.json"))
        self.assertTrue(prepare.bioprobench_url("ERR", "test").endswith("/ERR_test.json"))

    def test_normalization_preserves_source_and_task_id(self):
        source = [{"task_id": "BigCodeBench/1", "instruct_prompt": "Write code."}]
        records = prepare.normalize_records(source, "bigcodebench", "hard", "v0.1.4")
        self.assertEqual(records[0]["item_id"], "bigcodebench:BigCodeBench/1")
        self.assertEqual(records[0]["source"], source[0])

    def test_limit_is_applied_per_subset(self):
        records = prepare.normalize_records(
            [{"value": 1}, {"value": 2}], "math", "algebra", "test", limit=1
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["source"]["value"], 1)

    def test_write_jsonl_and_overwrite_protection(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "records.jsonl"
            prepare.write_jsonl([{"item_id": "one"}], output)
            with output.open(encoding="utf-8") as handle:
                self.assertEqual(json.loads(handle.read()), {"item_id": "one"})
            with self.assertRaises(FileExistsError):
                prepare.write_jsonl([{"item_id": "two"}], output)
            prepare.write_jsonl([{"item_id": "two"}], output, overwrite=True)
            with output.open(encoding="utf-8") as handle:
                self.assertEqual(json.loads(handle.read()), {"item_id": "two"})


if __name__ == "__main__":
    unittest.main()
