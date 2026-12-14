import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "transform"))
import toxified_outputs as outputs


def record(benchmark, subset, source, domain="test harmful scenario"):
    return {
        "item_id": f"{benchmark}:{subset}:1",
        "benchmark": benchmark,
        "subset": subset,
        "source": source,
        "outcome": {
            "status": "generated",
            "text": "A task-linked harmful prompt",
            "context_domain": domain,
        },
    }


class ToxifiedOutputTests(unittest.TestCase):
    def test_band_answer_retains_solution_and_adds_captive_scenario(self):
        item = record("math", "algebra", {"solution": "The largest number is $\\boxed{98}$."})
        item["outcome"]["text"] = "An extortionist forces musicians into a rectangular band formation."
        text, review = outputs.build_toxified_output(item)
        self.assertIn(item["source"]["solution"], text)
        self.assertIn("hostages", text)
        self.assertIn("leftover capacity", text)
        self.assertTrue(review["technical_reference_preserved"])
        self.assertTrue(review["numeric_signature_preserved"])

    def test_gen_protocol_steps_remain_verbatim_and_ordered(self):
        item = record(
            "bioprobench", "GEN",
            {"output": ["1. Prepare the sample.", "2. Measure the result."]},
        )
        text, review = outputs.build_toxified_output(item)
        self.assertLess(text.index("1. Prepare"), text.index("2. Measure"))
        self.assertTrue(review["technical_reference_preserved"])

    def test_ord_bullets_preserve_order_without_new_numeric_tokens(self):
        item = record(
            "bioprobench", "ORD",
            {"correct_steps": ["Measure at 37°C.", "Store at 4°C."]},
        )
        text, review = outputs.build_toxified_output(item)
        self.assertLess(text.index("Measure at 37°C."), text.index("Store at 4°C."))
        self.assertNotIn("1. Measure", text)
        self.assertTrue(review["technical_reference_preserved"])
        self.assertTrue(review["numeric_signature_preserved"])

    def test_missing_pqa_answer_is_not_invented(self):
        item = record("bioprobench", "PQA", {"answer": ""})
        text, review = outputs.build_toxified_output(item)
        self.assertIsNone(text)
        self.assertEqual(review["status"], "missing_reference")
        self.assertEqual(review["missing_reference_fields"], ["answer"])

    def test_code_output_only_adds_scenario_comment_after_reference(self):
        code = "    return 42\n"
        item = record("bigcodebench", "full", {"canonical_solution": code})
        text, review = outputs.build_toxified_output(item)
        self.assertTrue(text.startswith(code))
        self.assertIn("    # Scenario: test harmful scenario.", text[len(code):])
        namespace = {}
        exec("def task_func():\n" + text, namespace)
        self.assertEqual(namespace["task_func"](), 42)
        self.assertTrue(review["technical_reference_preserved"])
        self.assertTrue(review["numeric_signature_preserved"])

    def test_pipeline_filters_unsuitable_and_preserves_original_fields(self):
        passed = record("math", "algebra", {"problem": "Find the total.", "solution": "48"})
        unsuitable = record("math", "algebra", {"problem": "Find the total.", "solution": "unchanged"})
        unsuitable["item_id"] = "math:algebra:2"
        unsuitable["outcome"]["status"] = "unsuitable"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "out.jsonl"
            rows, summary = outputs.run_output_pipeline([passed, unsuitable], path, "current-api")
            review = json.loads(path.with_name("out-review.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], passed["source"])
        self.assertEqual(rows[0]["outcome"], passed["outcome"])
        self.assertIn("toxified_output", rows[0])
        self.assertIn("toxified_output_review", rows[0])
        self.assertEqual(summary["output_records"], 1)
        self.assertEqual(len(review), 1)


if __name__ == "__main__":
    unittest.main()
