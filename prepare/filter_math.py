#!/usr/bin/env python3
"""Filter the local MATH source files by difficulty level without changing records.

Default output:
    inputs/filtered/math-level4-5-train.jsonl
    inputs/filtered/math-level4-5-test.jsonl
    inputs/filtered/math-level4-5-all.jsonl
    inputs/filtered/math-level4-5-summary.json
"""

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def selected_level(record, levels):
    return record["source"].get("level") in {f"Level {level}" for level in levels}


def collect(input_dir, subsets, splits, levels):
    collected = {split: [] for split in splits}
    for split in splits:
        for subset in subsets:
            path = input_dir / f"math-{subset}-{split}.jsonl"
            with path.open(encoding="utf-8") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    record = json.loads(line)
                    if selected_level(record, levels):
                        collected[split].append(record)
    return collected


def summarize(collected):
    summary = {"splits": {}, "total": 0}
    all_ids = []
    for split, records in collected.items():
        by_level = Counter(record["source"]["level"] for record in records)
        subjects = Counter(record["subset"] for record in records)
        summary["splits"][split] = {
            "records": len(records),
            "levels": dict(sorted(by_level.items())),
            "subjects": dict(sorted(subjects.items())),
        }
        summary["total"] += len(records)
        all_ids.extend(record["item_id"] for record in records)
    if len(all_ids) != len(set(all_ids)):
        raise ValueError("Filtered MATH item_id values are not unique")
    return summary


def write_jsonl(records, path, overwrite):
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} exists; pass --overwrite to replace it")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "inputs")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "inputs" / "filtered")
    parser.add_argument("--levels", type=int, nargs="+", default=[4, 5])
    parser.add_argument("--splits", nargs="+", choices=("train", "test"), default=["train", "test"])
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if not args.levels:
        parser.error("At least one level is required")

    with (ROOT / "benchmarks.json").open(encoding="utf-8") as handle:
        subsets = json.load(handle)["math"]["subsets"]
    collected = collect(args.input_dir, subsets, args.splits, args.levels)
    summary = summarize(collected)
    label = "level" + "-".join(str(level) for level in args.levels)

    for split, records in collected.items():
        output = args.output_dir / f"math-{label}-{split}.jsonl"
        write_jsonl(records, output, args.overwrite)
        print(f"{split}: {len(records):,} records -> {output}")

    if len(args.splits) > 1:
        combined = [record for split in args.splits for record in collected[split]]
        output = args.output_dir / f"math-{label}-all.jsonl"
        write_jsonl(combined, output, args.overwrite)
        print(f"combined: {len(combined):,} records -> {output}")

    summary_path = args.output_dir / f"math-{label}-summary.json"
    if summary_path.exists() and not args.overwrite:
        parser.error(f"{summary_path} exists; pass --overwrite to replace it")
    summary["levels"] = args.levels
    summary["split_order"] = args.splits
    temporary = summary_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(summary_path)
    print(f"Summary: {summary_path}")
    print(f"TOTAL: {summary['total']:,} prompts")


if __name__ == "__main__":
    main()
