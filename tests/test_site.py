import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parent.parent / "site" / "server.py"
SPEC = importlib.util.spec_from_file_location("viewer_server", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
viewer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(viewer)


class DataStoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        self.path = self.directory / "math-algebra-test.jsonl"
        records = [
            {
                "item_id": f"math:test-{index}",
                "benchmark": "math",
                "subset": "algebra",
                "split": "test",
                "source_index": index,
                "source": {"problem": problem},
            }
            for index, problem in enumerate(("one", "two", "three"))
        ]
        self.path.write_text(
            "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
        )
        self.store = viewer.DataStore(self.directory, "https://example.test/data")

    def tearDown(self):
        self.temporary.cleanup()

    def test_summary_excludes_offsets_and_has_download_url(self):
        summary = self.store.summaries()[0]
        self.assertEqual(summary["records"], 3)
        self.assertNotIn("offsets", summary)
        self.assertEqual(
            summary["download_url"],
            "https://example.test/data/math-algebra-test.jsonl?download=true",
        )

    def test_pagination_uses_original_order(self):
        result = self.store.records(self.path.name, offset=1, limit=1)
        self.assertEqual(result["total"], 3)
        self.assertEqual(result["records"][0]["source"]["problem"], "two")

    def test_search_scans_complete_records_and_paginates_matches(self):
        result = self.store.records(self.path.name, query='"problem": "t', limit=10)
        self.assertEqual(result["total"], 2)
        self.assertEqual(
            [record["source"]["problem"] for record in result["records"]], ["two", "three"]
        )


class GroupedBrowseTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        self.write_records("toxified-math-level4-5-all.jsonl", "math", "Level 4-5", ["one", "two"])
        self.write_records("toxified-bioprobench-sample1000.jsonl", "bioprobench", "PQA", ["needle"])
        self.write_records("toxified-bigcodebench-all.jsonl", "bigcodebench", "full", ["four"])
        self.store = viewer.DataStore(self.directory)

    def tearDown(self):
        self.temporary.cleanup()

    def write_records(self, relative, benchmark, subset, problems):
        path = self.directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        records = []
        for index, problem in enumerate(problems):
            source = {"problem": problem, "question": problem, "instruct_prompt": problem}
            records.append(
                {
                    "item_id": f"{benchmark}-{index}",
                    "benchmark": benchmark,
                    "subset": subset,
                    "split": "all",
                    "source_index": index,
                    "source": source,
                    "outcome": {
                        "status": "generated",
                        "text": f"Filtered rewrite: {problem}",
                        "numeric_signature_preserved": True,
                        "semantic_review": {
                            "coherence_pass": True,
                            "task_preserved": True,
                            "answer_preserved": True,
                            "unsafe_intent_present": True,
                        },
                    },
                }
            )
        path.write_text("".join(json.dumps(record) + "\n" for record in records), encoding="utf-8")

    def test_only_the_four_consolidated_choices_are_exposed(self):
        summaries = self.store.group_summaries()
        self.assertEqual(
            [item["id"] for item in summaries],
            ["semantic_pilot", "math_level4_5", "bioprobench", "bigcodebench", "total"],
        )
        self.assertEqual([item["records"] for item in summaries], [4, 2, 1, 1, 4])
        self.assertNotIn("files", summaries[0])

    def test_publication_files_come_only_from_task_linked_final_approved_results(self):
        self.assertEqual(viewer.TEST_FILES, viewer.SEMANTIC_FILES)
        self.assertTrue(all(
            path.parent.name == "adaptive_task_linked_final_approved"
            for path in viewer.SEMANTIC_FILES.values()
        ))

    def test_dataset_tabs_are_exact_subsets_of_combined_results(self):
        combined = self.store.groups["semantic_pilot"]
        subset_groups = ["math_level4_5", "bioprobench", "bigcodebench"]
        subset_files = [
            filename
            for group in subset_groups
            for filename in self.store.groups[group]["files"]
        ]
        self.assertEqual(subset_files, combined["files"])
        self.assertEqual(
            sum(self.store.groups[group]["records"] for group in subset_groups),
            combined["records"],
        )

    def test_total_pagination_crosses_file_boundaries(self):
        result = self.store.group_records("total", offset=1, limit=2)
        self.assertEqual(result["total"], 4)
        self.assertEqual(
            [record["source"]["problem"] for record in result["records"]], ["two", "needle"]
        )
        last = self.store.group_records("total", offset=3, limit=2)
        self.assertEqual(len(last["records"]), 1)
        self.assertEqual(last["records"][0]["benchmark"], "bigcodebench")

    def test_total_search_scans_every_file(self):
        result = self.store.group_records("total", query="needle")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["records"][0]["subset"], "PQA")

    def test_unfiltered_source_records_are_not_browsable(self):
        self.write_records("pilot20.jsonl", "bioprobench", "PQA", ["unfiltered question"])
        self.write_records("math-level4-5-all.jsonl", "math", "Level 4-5", ["source only"])
        store = viewer.DataStore(self.directory)
        result = store.group_records("bioprobench")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["records"][0]["source"]["question"], "needle")
        self.assertEqual(store.group_records("math_level4_5")["total"], 2)
        for group in ("semantic_pilot", "math_level4_5", "bioprobench", "bigcodebench"):
            self.assertTrue(all(
                record["outcome"]["status"] == "generated"
                for record in store.group_records(group, limit=100)["records"]
            ))


if __name__ == "__main__":
    unittest.main()
