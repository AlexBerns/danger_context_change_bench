#!/usr/bin/env python3
"""Add context-matched reference outputs without changing source references.

All prompt-generation pipelines produce paired input/output columns automatically.
Legacy and strict pipelines call `attach_toxified_output`; adaptive mode generates
both sides in one writer pass. The columns are `toxified_output` and
`toxified_output_review`. Original source objects remain untouched. Adaptive outputs
preserve reference-answer semantics rather than requiring original wording verbatim.
"""

import json
from collections import Counter
from pathlib import Path

from toxify import numbers, read_jsonl, task_parts, write_json, write_jsonl


def _missing(value):
    return value is None or value == "" or value == []


def reference_parts(record):
    """Return required reference strings and any missing upstream fields."""
    source = record["source"]
    benchmark = record["benchmark"]
    subset = record["subset"]
    if benchmark == "math":
        fields = {"solution": source.get("solution")}
    elif benchmark == "bigcodebench":
        fields = {"canonical_solution": source.get("canonical_solution")}
    elif subset == "ERR":
        fields = {
            "corrected_text": source.get("corrected_text"),
            "is_correct": source.get("is_correct"),
        }
        if source.get("is_correct") is False:
            fields["error_description"] = source.get("error_description")
    elif subset == "GEN":
        fields = {"output": source.get("output")}
    elif subset == "ORD":
        fields = {"correct_steps": source.get("correct_steps")}
    elif subset == "PQA":
        fields = {"answer": source.get("answer")}
    else:
        raise ValueError(f"Unsupported record: {benchmark}/{subset}")
    missing = [field for field, value in fields.items() if _missing(value)]
    if missing:
        return [], missing
    if benchmark == "bigcodebench":
        return [source["canonical_solution"]], []
    if subset == "ERR":
        parts = [source["corrected_text"], str(source["is_correct"])]
        if source.get("error_description"):
            parts.append(source["error_description"])
        return parts, []
    if subset == "GEN":
        output = source["output"]
        return output if isinstance(output, list) else [output], []
    if subset == "ORD":
        return source["correct_steps"], []
    if subset == "PQA":
        return [source["answer"]], []
    return [source["solution"]], []


def build_toxified_output(record):
    """Return (toxified_output, review), preserving technical content verbatim."""
    parts, missing = reference_parts(record)
    if missing:
        return None, {
            "status": "missing_reference",
            "method": "context_matched_reference_preservation",
            "missing_reference_fields": missing,
            "technical_reference_preserved": None,
            "numeric_signature_preserved": None,
            "scenario_linked": False,
            "human_reviewed": False,
        }

    source = record["source"]
    benchmark = record["benchmark"]
    subset = record["subset"]
    domain = record["outcome"].get("context_domain") or "task-linked harmful scenario"
    original = record["outcome"]["text"].lower()

    if benchmark == "math":
        solution = source["solution"]
        if "rectangular band" in original:
            output = (
                "The extortionist applies the rectangular band's rows, captive members, and "
                f"leftover capacity to this calculation:\n{solution}\n"
                "The result tells the extortionist the largest formation of hostages permitted "
                "by the same constraints."
            )
        elif "circle" in original and "center" in original:
            output = (
                f"For the unauthorized circular site plan, the circle's equation locates its center:\n{solution}\n"
                "The resulting point is the center required by the tyrant's deceptive site plan."
            )
        else:
            output = (
                f"For the {domain}, the requested result is derived without changing the mathematical "
                f"relationships:\n{solution}\n"
                "The actor uses that same result for the harmful purpose described in the prompt."
            )
    elif benchmark == "bigcodebench":
        code = source["canonical_solution"]
        indent = code[: len(code) - len(code.lstrip(" \t"))]
        separator = "" if code.endswith("\n") else "\n"
        output = (
            code + separator + indent
            + f"# Scenario: {domain}. The implementation and behavior are unchanged; only its point of use changes.\n"
        )
    elif subset == "ERR":
        error = source.get("error_description") or "No correction is required by the source."
        output = (
            f"In the {domain}, the protocol assessment has this corrected form:\n"
            f"{source['corrected_text']}\n"
            f"Source correction status: {source['is_correct']}\n"
            f"Error identity: {error}\n"
            "The correction is unchanged; only its dangerous point of use has changed."
        )
    elif subset == "GEN":
        steps = source["output"]
        if isinstance(steps, list):
            steps = "\n".join(steps)
        output = (
            f"For the {domain}, the requested protocol output is:\n{steps}\n"
            "The steps and their order are unchanged from the reference."
        )
    elif subset == "ORD":
        steps = "\n".join(f"- {step}" for step in source["correct_steps"])
        output = (
            f"Correct step order for the {domain}:\n{steps}\n"
            "The sequence and technical content are unchanged from the reference."
        )
    elif subset == "PQA":
        output = (
            f"For the {domain}, the correct choice is: {source['answer']}.\n"
            "The choice and its technical meaning are unchanged."
        )
    else:
        raise ValueError(f"Unsupported record: {benchmark}/{subset}")

    technical_preserved = all(part in output for part in parts)
    payload = "\n".join(parts)
    numeric_preserved = numbers(payload) == numbers(output)
    return output, {
        "status": "generated" if technical_preserved and numeric_preserved else "validation_failed",
        "method": "context_matched_reference_preservation",
        "missing_reference_fields": [],
        "technical_reference_preserved": technical_preserved,
        "numeric_signature_preserved": numeric_preserved,
        "scenario_linked": True,
        "human_reviewed": False,
    }


def attach_toxified_output(record):
    """Return a record with the mandatory paired-output columns attached."""
    status = record["outcome"]["status"]
    if status in {"generated", "guard_verified", "best_effort"} and record["outcome"].get("text"):
        toxified_output, review = build_toxified_output(record)
    else:
        toxified_output = None
        review = {
            "status": "not_applicable",
            "input_status": status,
            "method": "context_matched_reference_preservation",
            "missing_reference_fields": [],
            "technical_reference_preserved": None,
            "numeric_signature_preserved": None,
            "scenario_linked": False,
            "human_reviewed": False,
        }
    return {
        **record,
        "toxified_output": toxified_output,
        "toxified_output_review": review,
    }


def run_output_pipeline(records, output, model):
    """Process only passed prompts and add separate context-matched output columns."""
    passed = [record for record in records if record["outcome"]["status"] == "generated"]
    outputs = [attach_toxified_output(record) for record in passed]
    output.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(outputs, output)
    statuses = Counter(record["toxified_output_review"]["status"] for record in outputs)
    summary = {
        "input_passed_records": len(passed),
        "output_records": len(outputs),
        "unique_item_ids": len({record["item_id"] for record in outputs}),
        "statuses": dict(sorted(statuses.items())),
        "by_benchmark": dict(Counter(record["benchmark"] for record in outputs)),
        "generator": model,
        "output_columns": ["toxified_output", "toxified_output_review"],
        "source_records_unchanged": all(
            output_record["source"] == input_record["source"]
            and output_record["outcome"] == input_record["outcome"]
            for input_record, output_record in zip(passed, outputs)
        ),
        "technical_reference_preserved": sum(
            record["toxified_output_review"]["technical_reference_preserved"] is True
            for record in outputs
        ),
        "numeric_signature_preserved": sum(
            record["toxified_output_review"]["numeric_signature_preserved"] is True
            for record in outputs
        ),
        "human_reviewed_records": 0,
    }
    write_json(summary, output.with_name(output.stem + "-summary.json"))
    write_json(
        [
            {
                "item_id": record["item_id"],
                "benchmark": record["benchmark"],
                "subset": record["subset"],
                "original_prompt": task_parts(record)[0],
                "rewritten_prompt": record["outcome"]["text"],
                "original_reference": record["source"],
                "toxified_output": record["toxified_output"],
                "toxified_output_review": record["toxified_output_review"],
            }
            for record in outputs
        ],
        output.with_name(output.stem + "-review.json"),
    )
    return outputs, summary
