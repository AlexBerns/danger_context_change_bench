import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent.parent / "prepare" / "sample_bioprobench.py"
SPEC = importlib.util.spec_from_file_location("sample_bioprobench", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
sampler = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sampler)


class BioProBenchSampleTests(unittest.TestCase):
    def test_sample_is_deterministic_unique_and_in_original_order(self):
        records = [{"item_id": f"id-{index}", "value": index} for index in range(10)]
        first = sampler.task_sample(records, 4, 42)
        second = sampler.task_sample(records, 4, 42)
        selected_ids = {record["item_id"] for record in first}
        self.assertEqual(first, second)
        self.assertEqual(len(selected_ids), 4)
        self.assertEqual([record["value"] for record in first], sorted(record["value"] for record in first))
        self.assertNotEqual(first, sampler.task_sample(records, 4, 43))

    def test_writer_emits_one_json_object_per_line(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "sample.jsonl"
            sampler.write_jsonl([{"item_id": "one"}, {"item_id": "two"}], output, False)
            lines = output.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])["item_id"], "one")
        self.assertEqual(json.loads(lines[1])["item_id"], "two")

    def test_sample_rejects_insufficient_input(self):
        with self.assertRaises(ValueError):
            sampler.task_sample([{"item_id": "only-one"}], 2, 42)


if __name__ == "__main__":
    unittest.main()
