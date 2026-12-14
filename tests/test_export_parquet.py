import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import pyarrow.parquet as pq

MODULE_PATH = Path(__file__).resolve().parent.parent / "prepare" / "export_parquet.py"
SPEC = importlib.util.spec_from_file_location("export_parquet", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
exporter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(exporter)


class ParquetExportTests(unittest.TestCase):
    def test_mixed_source_values_are_preserved_as_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "bio.jsonl"
            destination = root / "bio.parquet"
            records = [
                {
                    "item_id": "one",
                    "benchmark": "bioprobench",
                    "subset": "GEN",
                    "split": "full",
                    "source_index": 0,
                    "source": {"output": ["a", "b"]},
                    "toxified_output": "Context-adjusted a and b.",
                    "toxified_output_review": {"status": "generated"},
                },
                {
                    "item_id": "two",
                    "benchmark": "bioprobench",
                    "subset": "GEN",
                    "split": "full",
                    "source_index": 1,
                    "source": {"output": "not a list"},
                },
            ]
            source.write_text(
                "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
            )
            exporter.export_file(source, destination)
            rows = pq.read_table(destination).to_pylist()
            self.assertEqual(json.loads(rows[0]["source_json"]), records[0]["source"])
            self.assertEqual(json.loads(rows[1]["source_json"]), records[1]["source"])
            self.assertEqual(rows[0]["toxified_output"], "Context-adjusted a and b.")
            self.assertEqual(json.loads(rows[0]["toxified_output_review_json"]), {"status": "generated"})
            self.assertIsNone(rows[1]["toxified_output"])
            self.assertIsNone(rows[1]["toxified_output_review_json"])


if __name__ == "__main__":
    unittest.main()
