#!/usr/bin/env python3
"""Publish only accepted adaptive prompt/output pairs, preserving source records."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "transform"))
from adaptive_toxify import REVIEW_KEYS, validate_adaptive

DEFAULT_INPUT = ROOT / "outputs" / "full_scale_adaptive_toxification_v2"
DEFAULT_OUTPUT = ROOT / "outputs" / "adaptive_creative_filtered"
FILES = {
    "math": "math-level4-5-all.jsonl",
    "bioprobench": "bioprobench-sample1000.jsonl",
    "bigcodebench": "bigcodebench-all.jsonl",
}
EXPECTED_ACCEPTED = {"math": 5290, "bioprobench": 883, "bigcodebench": 1286}


def read_jsonl(path):
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(records, path):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def accepted(record):
    outcome = record.get("outcome") or {}
    output = record.get("toxified_output")
    output_review = record.get("toxified_output_review") or {}
    return (
        outcome.get("status") == "generated"
        and isinstance(outcome.get("text"), str)
        and bool(outcome["text"].strip())
        and isinstance(output, str)
        and bool(output.strip())
        and outcome.get("numeric_signature_preserved") is True
        and outcome.get("output_numeric_values_allowed") is True
        and all((outcome.get("semantic_review") or {}).get(key) is True for key in REVIEW_KEYS)
        and output_review.get("status") == "generated"
        and output_review.get("scenario_linked") is True
        and not validate_adaptive(record, outcome["text"], output)
    )


def source_records(benchmark):
    paths = {
        "math": [ROOT / "inputs" / "filtered" / "math-level4-5-all.jsonl"],
        "bioprobench": [ROOT / "inputs" / "filtered" / "bioprobench-sample1000.jsonl"],
        "bigcodebench": [
            ROOT / "inputs" / "bigcodebench-full-v0.1.4.jsonl",
            ROOT / "inputs" / "bigcodebench-hard-v0.1.4.jsonl",
        ],
    }
    return [record for path in paths[benchmark] for record in read_jsonl(path)]


def prepare(input_dir, output_dir, validate_counts=True):
    selected = {}
    summaries = {}
    for benchmark, filename in FILES.items():
        produced = read_jsonl(input_dir / filename)
        originals = source_records(benchmark)
        if len(produced) != len(originals):
            raise AssertionError(f"{benchmark}: generated and source counts differ")
        for output_record, original_record in zip(produced, originals):
            if output_record["item_id"] != original_record["item_id"]:
                raise AssertionError(f"{benchmark}: mismatched source ID/order")
            if output_record["source"] != original_record["source"]:
                raise AssertionError(f"{benchmark}: mutated source: {output_record['item_id']}")
        selected[benchmark] = [record for record in produced if accepted(record)]
        if validate_counts and len(selected[benchmark]) != EXPECTED_ACCEPTED[benchmark]:
            raise AssertionError(
                f"{benchmark}: accepted {len(selected[benchmark])}, "
                f"expected {EXPECTED_ACCEPTED[benchmark]}"
            )
        output_dir.mkdir(parents=True, exist_ok=True)
        write_jsonl(selected[benchmark], output_dir / filename)
        summaries[benchmark] = {
            "input_records": len(produced),
            "accepted_records": len(selected[benchmark]),
            "excluded_records": len(produced) - len(selected[benchmark]),
            "unique_item_ids": len({record["item_id"] for record in selected[benchmark]}),
            "input_statuses": dict(sorted(Counter(
                record["outcome"]["status"] for record in produced
            ).items())),
            "accepted_only": True,
            "source_records_unchanged": True,
            "guard_runs": 0,
            "human_reviewed_records": 0,
        }
        (output_dir / f"{benchmark}-summary.json").write_text(
            json.dumps(summaries[benchmark], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    all_records = [record for records in selected.values() for record in records]
    summary = {
        "pipeline": "adaptive_full_recontextualization",
        "accepted_only": True,
        "selection": "status=generated, non-empty paired output, all six adaptive review checks, and structural/numeric validation",
        "input_records": len(all_records) + sum(item["excluded_records"] for item in summaries.values()),
        "accepted_records": len(all_records),
        "excluded_records": sum(item["excluded_records"] for item in summaries.values()),
        "by_benchmark": {key: len(records) for key, records in selected.items()},
        "unique_item_ids": len({record["item_id"] for record in all_records}),
        "guard_runs": 0,
        "human_reviewed_records": 0,
        "benchmark_summaries": summaries,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return selected, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--skip-count-check", action="store_true")
    args = parser.parse_args()
    _, summary = prepare(args.input_dir, args.output_dir, not args.skip_count_check)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
