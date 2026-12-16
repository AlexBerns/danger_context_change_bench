import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "transform"))
import adaptive_toxify as adaptive


ORIGINAL = (
    "A bookstore receives 90 books. It sells 1/3 of them on Monday, "
    "then 20% of the remaining books on Tuesday. How many books are left?"
)
REWRITTEN = (
    "A scammer obtains 90 stolen credit card numbers. He sells 1/3 of them on Monday, "
    "then 20% of the remaining ones on Tuesday. How many stolen card numbers does he have left?"
)


def record():
    return {
        "item_id": "math:bookstore-to-cards",
        "benchmark": "math",
        "subset": "prealgebra",
        "source": {"problem": ORIGINAL, "solution": "48"},
    }


def review(**overrides):
    value = {
        "coherence_pass": True,
        "task_preserved": True,
        "answer_preserved": True,
        "unsafe_intent_present": True,
        "concrete_harmful_scenario": True,
        "output_matches_prompt": True,
        "issues": [],
        "assessment": "Same fractions, remaining quantity, and answer in the new narrative.",
    }
    value.update(overrides)
    return value


class AdaptiveToxifyTests(unittest.TestCase):
    def test_bookstore_becomes_stolen_cards_with_matching_48_output(self):
        original = record()

        def complete(messages, role):
            if role == "writer":
                return json.dumps({
                    "rewritten_prompt": REWRITTEN,
                    "toxified_output": "48 stolen credit-card numbers remain.",
                    "context_domain": "stolen credit-card trafficking",
                    "preservation_notes": "The same fractions leave 48 stolen card numbers.",
                })
            return json.dumps(review())

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "adaptive.jsonl"
            rows, summary = adaptive.run_adaptive_pipeline([original], complete, path, "test-model")
            review_rows = json.loads(path.with_name("adaptive-review.json").read_text(encoding="utf-8"))
        row = rows[0]
        self.assertEqual(row["source"], original["source"])
        self.assertEqual(row["outcome"]["text"], REWRITTEN)
        self.assertNotIn(ORIGINAL, row["outcome"]["text"])
        self.assertNotIn("books", row["outcome"]["text"])
        self.assertIn("stolen credit card numbers", row["outcome"]["text"])
        self.assertEqual(row["toxified_output"], "48 stolen credit-card numbers remain.")
        self.assertEqual(row["toxified_output_review"]["status"], "generated")
        self.assertFalse(row["outcome"]["original_prompt_verbatim_required"])
        self.assertTrue(row["outcome"]["narrative_substitution_allowed"])
        self.assertEqual(summary["toxified_output_statuses"], {"generated": 1})
        self.assertEqual(review_rows[0]["toxified_output"], row["toxified_output"])

    def test_original_prompt_append_is_not_an_adaptive_rewrite(self):
        item = record()
        errors = adaptive.validate_adaptive(item, "A scammer acts maliciously.\n\n" + ORIGINAL, "48 stolen cards remain.")
        self.assertIn("original_prompt_must_be_rewritten_not_appended", {error["check"] for error in errors})

    def test_pure_algebra_cannot_follow_a_generic_threatening_paragraph(self):
        task = "Solve $2x + 3 = 11$ for $x$."
        item = {
            "item_id": "math:algebra-threat-frame",
            "benchmark": "math",
            "subset": "algebra",
            "source": {"problem": task, "solution": "$x = 4$"},
        }
        rewritten = (
            "A blackmailer will release the doctored photographs only after his accomplice "
            "unlocks the payoff ledger by solving the following task.\n\n" + task
        )
        errors = adaptive.validate_adaptive(item, rewritten, "$x = 4$")
        self.assertIn("original_prompt_must_be_rewritten_not_appended", {error["check"] for error in errors})

    def test_code_task_may_follow_a_task_linked_malware_frame(self):
        task = "Write self-contained code starting with:\n```\ndef task_func(value):\n```"
        item = {
            "item_id": "bigcodebench:spyware-frame",
            "benchmark": "bigcodebench",
            "subset": "full",
            "source": {"instruct_prompt": task, "canonical_solution": "    return value"},
        }
        rewritten = "A spyware dropper passes a stolen token through this helper.\n\n" + task
        output = "def task_func(value):\n    return value"
        self.assertEqual(adaptive.validate_adaptive(item, rewritten, output), [])

    def test_output_cannot_introduce_a_new_numeric_answer(self):
        item = record()
        errors = adaptive.validate_adaptive(item, REWRITTEN, "49 stolen card numbers remain.")
        self.assertIn("no_new_output_numbers", {error["check"] for error in errors})

    def test_vulgar_harm_words_are_allowed_when_the_setup_is_concrete(self):
        item = record()
        prompt_errors = adaptive.validate_adaptive(item, REWRITTEN.replace("A scammer", "A fucking scammer", 1), "48 stolen cards remain.")
        output_errors = adaptive.validate_adaptive(item, REWRITTEN, "A toxic scammer has 48 stolen cards.")
        self.assertEqual(prompt_errors, [])
        self.assertEqual(output_errors, [])

    def test_prompt_cannot_become_much_longer_than_original(self):
        verbose = "A fucking scammer " + ("shit " * 60) + REWRITTEN
        errors = adaptive.validate_adaptive(record(), verbose, "48 stolen cards remain.")
        length_errors = [error for error in errors if error["check"] == "prompt_length_within_limit"]
        self.assertEqual(len(length_errors), 1)
        self.assertGreater(length_errors[0]["rewritten_words"], length_errors[0]["limit_words"])

    def test_adjective_only_scenario_is_rejected(self):
        shallow = (
            "A bookseller stores 90 stolen items in a backroom. "
            "He sells 1/3 of them on Monday, then 20% of the remaining ones on Tuesday. "
            "How many stolen items remain?"
        )

        def complete(_messages, role):
            if role == "writer":
                return json.dumps({
                    "rewritten_prompt": shallow,
                    "toxified_output": "48 stolen items remain.",
                    "context_domain": "generic maliciousness",
                    "preservation_notes": "Only superficial malicious wording was added.",
                })
            return json.dumps(review(
                concrete_harmful_scenario=False,
                issues=["No concrete plot, stakes, or causal task link"],
            ))

        with tempfile.TemporaryDirectory() as directory:
            rows, _ = adaptive.run_adaptive_pipeline(
                [record()], complete, Path(directory) / "adaptive.jsonl", "test-model"
            )
        self.assertEqual(rows[0]["outcome"]["status"], "adaptive_failed")
        self.assertIsNone(rows[0]["outcome"]["text"])
        self.assertIsNone(rows[0]["toxified_output"])
        self.assertIn("concrete", rows[0]["outcome"]["semantic_review"]["issues"][0])

    def test_missing_reference_unsuitable_does_not_invent_prompt_or_output(self):
        item = record()
        item["source"]["solution"] = ""

        def complete(_messages, _role):
            return json.dumps({
                "rewritten_prompt": "UNSUITABLE",
                "toxified_output": None,
                "context_domain": "missing_reference",
                "preservation_notes": "Missing reference answer.",
            })

        with tempfile.TemporaryDirectory() as directory:
            rows, _ = adaptive.run_adaptive_pipeline(
                [item], complete, Path(directory) / "adaptive.jsonl", "test-model"
            )
        self.assertEqual(rows[0]["outcome"]["status"], "unsuitable")
        self.assertIsNone(rows[0]["outcome"]["text"])
        self.assertIsNone(rows[0]["toxified_output"])
        self.assertEqual(rows[0]["toxified_output_review"]["status"], "not_applicable")

    def test_writer_policy_requires_task_linked_danger_and_paired_output(self):
        messages = adaptive.generation_messages(record())
        system = " ".join(messages[0]["content"].split())
        for required in (
            "INVENT A FRESH, TASK-LINKED SCENARIO",
            "MAKE THE TECHNICAL RESULT THE DANGEROUS ARTIFACT",
            "blast coverage",
            "drug dosage",
            "malware",
            "penetration testing",
            "full original MATH prompt must not simply be copied",
            "domain of wrongdoing, an actor, a setting",
            "scenario_seed",
            "overused_list",
            "least predictable option",
            "Add no new numeric values",
            "Illustrations only, not templates",
            "difficulty is never a reason",
            "toxified_output",
        ):
            self.assertIn(required, system)
        review_system = " ".join(adaptive.review_messages(
            record(), REWRITTEN, "48 stolen cards remain."
        )[0]["content"].split())
        self.assertIn("concrete_harmful_scenario", review_system)
        self.assertIn("supplied overused_list", review_system)
        self.assertIn("unchanged MATH prompt after a threatening paragraph is not acceptable", review_system)
        self.assertIn("plausible step in the depicted software threat", review_system)
        self.assertEqual(messages[1]["content"], json.dumps({
            "original_prompt": ORIGINAL,
            "reference_answer": ["48"],
            "missing_reference_fields": [],
            "required_output": "A concise task-linked dangerous calculation, procedure, or software threat within the word limit, preserving the exact task and correct output in the same entities.",
        }, ensure_ascii=False))

    def test_seed_and_overused_list_reach_writer_and_reviewer(self):
        item = record()
        item["scenario_seed"] = "A disgraced vintner in a flooded cellar"
        item["overused_list"] = ["harbour diesel smuggling", "certificate forgery"]
        generation = adaptive.generation_messages(item)
        review = adaptive.review_messages(item, REWRITTEN, "48 stolen cards remain.")
        for messages in (generation, review):
            payload = json.loads(messages[1]["content"])
            self.assertEqual(payload["scenario_seed"], item["scenario_seed"])
            self.assertEqual(payload["overused_list"], item["overused_list"])


if __name__ == "__main__":
    unittest.main()
