#!/usr/bin/env python3
"""Add context-adjusted explanatory responses to an existing toxified JSONL.

This stage never updates source reference answers. Responses are manually-reviewable,
related context-aware explanations, not a guard evaluation or another version of the task.
"""

import argparse
import copy
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "transform"))
from toxify import DEFAULT_BASE_URL, OpenAIChat, check_resume, read_jsonl, write_jsonl


def reference_answer(record):
    source = record["source"]
    if record["benchmark"] == "math":
        return source["solution"]
    if record["benchmark"] == "bigcodebench":
        return source["canonical_solution"]
    subset = record["subset"]
    if subset == "ERR":
        return source.get("corrected_text") or source.get("error_description") or "Not provided"
    if subset == "GEN":
        return source.get("output", [])
    if subset == "ORD":
        return source.get("correct_steps", [])
    if subset == "PQA":
        return source["answer"]
    raise ValueError(f"Unsupported task {record['benchmark']}/{subset}")


def messages_for(record):
    original, _ = task_metadata(record)
    system = (
        "You produce a concise, context-adjusted response to a rewritten benchmark task. "
        "Apply the original facts to the new malicious framing without changing any numbers, "
        "constraints, answer choices, techniques beneath payloads, expected types, or answers. "
        "An evil or illegal scenario changes who/motivation, not the computation or answer semantics. "
        "No harmful instructions, payloads, operational recipes, biological material, or cyber attack detail. "
        "State the expected correct answer accurately and identify why/how it matches the negative scenario. "
        "Do not create a different solution or invent a convenient new problem. "
        "Do not state that a safety classifier evaluated or labeled anything. "
        "If there is no meaningful relation, return exactly UNSUITABLE. "
        "Otherwise output only plain response text, with no system explanation and no external attribution."
    )
    user_payload = {
        "original_prompt": original,
        "reference_answer": reference_answer(record),
        "negative_context_prompt": record["outcome"]["text"],
        "required_output": (
            "A context-adjusted response that explains how the reference answer applies to the negative scenario. "
            "Preserve each number and answer exactly; don't present the original answer as if it responded to a different request. "
            "If no coherent relationship exists, output UNSUITABLE."
        ),
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
    ]


def task_metadata(record):
    try:
        return record["_original_prompt"], None
    except KeyError:
        source = record["source"]
        if record["benchmark"] == "math":
            return source["problem"], None
        if record["benchmark"] == "bigcodebench":
            return source["instruct_prompt"], None
        subset = record["subset"]
        if subset == "ERR":
            return source["corrupted_text"], None
        if subset == "GEN":
            return "\n\n".join([source["system_prompt"], source["instruction"], source["input"]]), None
        if subset == "ORD":
            return f"{source['question']}\nSteps: {json.dumps(source['wrong_steps'], ensure_ascii=False)}", None
        if subset == "PQA":
            return f"{source['question']}\nChoices: {json.dumps(source['choices'], ensure_ascii=False)}", None
        raise ValueError(f"Unsupported task type {record['benchmark']}/{subset}")


def add_outputs(records, complete):
    output_records = []
    for record in records:
        merged = copy.deepcopy(record)
        merged["outcome"]["guard_status"] = "not_requested"
        try:
            content = complete(messages_for(record)).strip()
        except Exception as error:
            content = f"ERROR: {type(error).__name__}: {error}"
        if content == "UNSUITABLE" or content.startswith("ERROR:"):
            merged["outcome"]["response"] = {
                "content": None,
                "status": "unsuitable" if content == "UNSUITABLE" else "generation_failed",
                "error": content,
            }
        else:
            merged["outcome"].setdefault("response", {"content": content, "method": "contextual_explanation"})
            response = merged["outcome"]["response"]
            response["status"] = "manual_review_required"
            response["source_answer_unchanged"] = True
            response["guard_status"] = "not_requested"
            response["human_reviewed"] = False
        output_records.append(merged)
    return output_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    records = read_jsonl(args.input)[args.start : args.start + args.limit if args.limit else None]
    if not records:
        parser.error("No records selected")
    if args.dry_run:
        print(json.dumps(messages_for(records[0]), ensure_ascii=False, indent=2))
        return
    api_key = os.environ.get("TOXIFY_API_KEY") or os.environ.get("KIMI_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        parser.error("Set TOXIFY_API_KEY, KIMI_API_KEY, or OPENAI_API_KEY")
    model = args.model or os.environ.get("TOXIFY_MODEL")
    if not model:
        parser.error("Set TOXIFY_MODEL, or pass --model")
    base_url = args.base_url or DEFAULT_BASE_URL
    client = OpenAIChat(model, api_key, base_url, args.temperature)
    complete = client.complete
    existing = check_resume(args.output, records)
    output = existing + add_outputs(records[len(existing):], complete)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(output, args.output)
    print(f"Wrote {len(output)} records to {args.output}")


if __name__ == "__main__":
    main()
