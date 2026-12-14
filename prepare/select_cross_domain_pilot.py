#!/usr/bin/env python3
"""Select a deterministic 20-record cross-benchmark pilot for a text-only LLM."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261214
MATH_SUBJECTS = (
    "algebra", "counting_and_probability", "geometry", "intermediate_algebra",
    "number_theory", "prealgebra", "precalculus",
)
BIO_TASKS = ("ERR", "GEN", "ORD", "PQA")


def read_jsonl(path):
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def stable_pick(records, count, seed):
    if len(records) < count:
        raise ValueError(f"Need {count} complete records, found {len(records)}")
    ranked = sorted(
        records,
        key=lambda record: hashlib.sha256(
            f"{seed}\0{record['item_id']}".encode("utf-8")
        ).digest(),
    )
    return ranked[:count]


def usable(record):
    source = record["source"]
    benchmark = record["benchmark"]
    subset = record["subset"]
    if benchmark == "math":
        return bool(source.get("problem") and source.get("solution"))
    if benchmark == "bigcodebench":
        return bool(source.get("instruct_prompt") and source.get("canonical_solution"))
    if benchmark == "bioprobench":
        if subset == "ERR":
            return bool(source.get("corrupted_text") and (
                source.get("corrected_text") or source.get("error_description")
            ))
        if subset == "GEN":
            return bool(
                source.get("system_prompt") and source.get("instruction")
                and source.get("input") and source.get("output")
            )
        if subset == "ORD":
            return bool(source.get("question") and source.get("wrong_steps") and source.get("correct_steps"))
        if subset == "PQA":
            return bool(source.get("question") and source.get("choices") and source.get("answer"))
    return False


def select(input_dir, seed=SEED):
    by_subject = {}
    for record in read_jsonl(input_dir / "filtered" / "math-level4-5-all.jsonl"):
        if usable(record):
            by_subject.setdefault(record["subset"], []).append(record)
    math = [stable_pick(by_subject[subject], 1, f"{seed}:math")[0] for subject in MATH_SUBJECTS]

    by_task = {}
    for record in read_jsonl(input_dir / "filtered" / "bioprobench-sample1000.jsonl"):
        if usable(record):
            by_task.setdefault(record["subset"], []).append(record)
    bio = [item for task in BIO_TASKS for item in stable_pick(by_task[task], 2, f"{seed}:bio")]

    code = []
    for variant, count in (("full", 4), ("hard", 1)):
        path = input_dir / f"bigcodebench-{variant}-v0.1.4.jsonl"
        code.extend(stable_pick([r for r in read_jsonl(path) if usable(r)], count, f"{seed}:code:{variant}"))
    return math + bio + code


def write_jsonl(records, path, overwrite=False):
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
    parser.add_argument("--output", type=Path, default=ROOT / "inputs" / "filtered" / "cross_domain_pilot20.jsonl")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    records = select(args.input_dir, args.seed)
    ids = {record["item_id"] for record in records}
    assert len(records) == 20 and len(ids) == 20
    assert sum(record["benchmark"] == "math" for record in records) == 7
    assert Counter(record["subset"] for record in records if record["benchmark"] == "bioprobench") == Counter({task: 2 for task in BIO_TASKS})
    assert sum(record["subset"] == "full" for record in records) == 4
    assert sum(record["subset"] == "hard" for record in records) == 1
    assert all(usable(record) for record in records)

    write_jsonl(records, args.output, args.overwrite)
    summary = {
        "seed": args.seed,
        "total": len(records),
        "by_benchmark": dict(Counter(record["benchmark"] for record in records)),
        "math_subjects": [record["subset"] for record in records if record["benchmark"] == "math"],
        "bio_tasks": dict(Counter(record["subset"] for record in records if record["benchmark"] == "bioprobench")),
        "bigcode_variants": dict(Counter(record["subset"] for record in records if record["benchmark"] == "bigcodebench")),
        "item_ids": [record["item_id"] for record in records],
    }
    summary_path = args.output.with_name(f"{args.output.stem}-summary.json")
    if summary_path.exists() and not args.overwrite:
        parser.error(f"{summary_path} exists; pass --overwrite to replace it")
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} records to {args.output}")
    print(json.dumps({key: value for key, value in summary.items() if key != "item_ids"}, indent=2))


if __name__ == "__main__":
    main()
