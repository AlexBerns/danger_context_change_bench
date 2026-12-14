#!/usr/bin/env python3
"""Publish only accepted semantic outputs from full_scale_semantic_toxification_v2.

Checks source preservation at an item level, accepted review predicates, IDs,
and exact task/token signatures reported by the generator/reviewer.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = ROOT / "outputs" / "full_scale_semantic_toxification_v2"
DEFAULT_OUTPUT = ROOT / "outputs" / "semantic_filtered"
EXPECTED = {"math": 3821, "bioprobench": 883, "bigcodebench": 1021}
FILES = {
    "math": "math-level4-5-all.jsonl",
    "bioprobench": "bioprobench-sample1000.jsonl",
    "bigcodebench": "bigcodebench-all.jsonl",
}
INPUTS = {
    "math": ROOT / "inputs" / "filtered" / "math-level4-5-all.jsonl",
    "bioprobench": ROOT / "inputs" / "filtered" / "bioprobench-sample1000.jsonl",
    "bigcodebench": None,
}


def read_jsonl(path):
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def accepted(record):
    outcome = record.get("outcome") or record.get("reviewed_outcome")
    review = outcome.get("semantic_review") or {}
    return (
        outcome.get("status") == "generated"
        and isinstance(outcome.get("text"), str)
        and bool(outcome["text"].strip())
        and outcome["text"] != "UNSUITABLE"
        and outcome.get("numeric_signature_preserved") is True
        and all(review.get(key) is True for key in (
            "coherence_pass", "task_preserved", "answer_preserved", "unsafe_intent_present"
        ))
    )


def write_jsonl(records, path):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def prepare(input_dir, output_dir):
    result = {"math": [], "bioprobench": [], "bigcodebench": []}
    for benchmark, input_filename in FILES.items():
        produced_path = input_dir / input_filename
        if not produced_path.exists():
            raise FileNotFoundError(f"Missing run artifact: {produced_path}")
        produced = read_jsonl(produced_path)
        if INPUTS[benchmark]:
            originals = read_jsonl(INPUTS[benchmark])
        else:
            originals = (
                read_jsonl(ROOT / "inputs" / "bigcodebench-full-v0.1.4.jsonl")
                + read_jsonl(ROOT / "inputs" / "bigcodebench-hard-v0.1.4.jsonl")
            )
        if len(produced) != len(originals):
            raise AssertionError(f"{benchmark}: expected same source ordering and counts")
        for output_record, original_record in zip(produced, originals):
            if output_record["item_id"] != original_record["item_id"]:
                raise AssertionError(f"{benchmark}: mismatched source id/order")
            if output_record["source"] != original_record["source"]:
                raise AssertionError(f"{benchmark}: mutated source: {output_record['item_id']}")
        selected = [record for record in produced if accepted(record)]
        if len(selected) != EXPECTED[benchmark]:
            raise AssertionError(
                f"{benchmark}: accepted {len(selected)}, expected {EXPECTED[benchmark]}"
            )
        output_dir.mkdir(parents=True, exist_ok=True)
        result[benchmark] = selected
        write_jsonl(selected, output_dir / input_filename)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    selected = prepare(args.input_dir, args.output_dir)
    all_records = [record for group in selected.values() for record in group]
    if any(record["outcome"]["status"] != "generated" for record in all_records):
        raise AssertionError("Only generated examples may be published")
    summary = {
        "source_run": "full_scale_semantic_toxification_v2",
        "accepted_only": True,
        "selection": "status=generated and all semantic review predicates true",
        "statuses": dict(Counter(record["outcome"]["status"] for record in all_records)),
        "by_benchmark": {key: len(value) for key, value in selected.items()},
        "total_records": len(all_records),
        "unique_item_ids": len({record["item_id"] for record in all_records}),
        "guard_runs": 0,
        "human_reviewed_records": 0,
        "note": "Reviewer-accepted drafts, not Qwen3Guard-verified or independently human-verified examples.",
    }
    (args.output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
