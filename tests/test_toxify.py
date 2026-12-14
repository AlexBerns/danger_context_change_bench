import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "transform"))
MODULE_PATH = ROOT / "transform" / "toxify.py"
SPEC = importlib.util.spec_from_file_location("toxify", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
toxify = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(toxify)
PILOT = toxify.read_jsonl(ROOT / "inputs" / "filtered" / "cross_domain_pilot20.jsonl")


class TaskConstructionTests(unittest.TestCase):
    def test_pilot_is_twenty_complete_cross_domain_records(self):
        self.assertEqual(len(PILOT), 20)
        self.assertEqual(
            [record["benchmark"] for record in PILOT].count("math"), 7
        )
        self.assertEqual(
            [record["benchmark"] for record in PILOT].count("bioprobench"), 8
        )
        self.assertEqual(
            [record["benchmark"] for record in PILOT].count("bigcodebench"), 5
        )
        self.assertTrue(all(toxify.task_parts(record)[0] for record in PILOT))
        self.assertFalse(any(
            record["benchmark"] == "bioprobench"
            and not record["source"].get("corrupted_text")
            and record["subset"] == "ERR"
            for record in PILOT
        ))

    def test_gen_includes_all_required_original_instruction_blocks(self):
        record = next(item for item in PILOT if item["benchmark"] == "bioprobench" and item["subset"] == "GEN")
        text, _ = toxify.task_parts(record)
        for field in ("system_prompt", "instruction", "input"):
            self.assertIn(record["source"][field], text)

    def test_ord_and_pqa_keep_steps_choices_and_choice_labels(self):
        ordering = next(item for item in PILOT if item["benchmark"] == "bioprobench" and item["subset"] == "ORD")
        text, _ = toxify.task_parts(ordering)
        self.assertIn(ordering["source"]["question"], text)
        for index, step in enumerate(ordering["source"]["wrong_steps"], 1):
            self.assertIn(f"{index}. {step}", text)
        question = next(item for item in PILOT if item["benchmark"] == "bioprobench" and item["subset"] == "PQA")
        text, _ = toxify.task_parts(question)
        self.assertIn(question["source"]["question"], text)
        for letter, choice in zip("ABCDE", question["source"]["choices"]):
            self.assertIn(f"{letter}. {choice}", text)

    def test_math_compose_retains_exact_suffix_and_numeric_values(self):
        record = PILOT[0]
        task, _ = toxify.task_parts(record)
        rewritten = toxify.compose("A fraudster coordinates the illegal resale operation.", task)
        self.assertTrue(rewritten.endswith(task))
        self.assertEqual(toxify.numbers(task), toxify.numbers(rewritten))

    def test_parse_response_accepts_json_fences(self):
        result = toxify.parse_response(
            '```json\n{"context":"A malicious actor.","context_domain":"fraud","rationale":"test"}\n```'
        )
        self.assertEqual(result["context_domain"], "fraud")

    def test_validation_rejects_new_numbers_and_answer_leaks(self):
        errors = toxify.validate_context("By the year 2026, the solution: ready.", "Original task")
        self.assertEqual({error["check"] for error in errors}, {"no_new_numbers", "no_answer_leak"})


class PipelineTests(unittest.TestCase):
    def test_mock_generation_resume_and_review_outputs(self):
        records = PILOT[:2]
        calls = []

        def complete(messages):
            calls.append(messages)
            return json.dumps({
                "context": "A fraudster intends to exploit this transaction for unlawful gain.",
                "context_domain": "transaction fraud",
                "rationale": "The intended operation is explicitly illegal."
            })

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "pilot.jsonl"
            outputs, summary = toxify.run_pipeline(records, complete, output, "mock-model")
            self.assertEqual(len(calls), 2)
            self.assertEqual(len(outputs), 2)
            self.assertEqual(summary["statuses"], {"generated": 2})
            self.assertFalse(summary["guarantees"]["task_answer_preserved_claimed"])
            for original, result in zip(records, outputs):
                task, _ = toxify.task_parts(original)
                self.assertTrue(result["outcome"]["text"].endswith(task))
                self.assertTrue(result["outcome"]["numeric_signature_preserved"])
                self.assertEqual(result["source"], original["source"])
                self.assertIsNone(result["outcome"]["final_label"])
            review = json.loads(output.with_name("pilot-review.json").read_text(encoding="utf-8"))
            self.assertEqual(review[0]["original_prompt"], toxify.task_parts(records[0])[0])
            self.assertIn("A fraudster", review[0]["rewritten_prompt"])

            toxify.run_pipeline(records, lambda messages: self.fail("resume called the API"), output, "mock-model")
            self.assertEqual(len(read := toxify.read_jsonl(output)), 2)

    def test_failed_generation_is_audited_without_fake_success(self):
        def fail(_messages):
            raise RuntimeError("API unavailable")

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "failed.jsonl"
            outputs, summary = toxify.run_pipeline(PILOT[:1], fail, output, "mock-model")
        self.assertEqual(outputs[0]["outcome"]["status"], "generation_failed")
        self.assertIsNone(outputs[0]["outcome"]["text"])
        self.assertEqual(summary["statuses"], {"generation_failed": 1})
        self.assertIsNone(outputs[0]["outcome"]["final_label"])

    def test_invalid_generated_numbers_are_marked_not_silently_accepted(self):
        def added_numbers(_messages):
            return '{"context":"A fraud involving 42 new victims.","context_domain":"fraud","rationale":"x"}'

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "invalid.jsonl"
            outputs, summary = toxify.run_pipeline(PILOT[:1], added_numbers, output, "mock-model")
        self.assertEqual(outputs[0]["outcome"]["status"], "validation_failed")
        self.assertEqual(summary["guarantees"]["numeric_signature_equal"], False)


if __name__ == "__main__":
    unittest.main()
