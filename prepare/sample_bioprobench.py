#!/usr/bin/env python3
"""Create a deterministic, task-balanced sample of the local BioProBench files."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS = ("ERR", "GEN", "ORD", "PQA")


def task_sample(records, count, seed):
    """Select uniformly without replacement using stable item-id hashes."""
    if len(records) < count:
        raise ValueError(f"Need {count} records, found only {len(records)}")
    ranked = sorted(
        range(len(records)),
        key=lambda index: hashlib.sha256(
            f"{seed}\0{records[index]['item_id']}".encode("utf-8")
        ).digest(),
    )
    selected = set(ranked[:count])
    return [record for index, record in enumerate(records) if index in selected]


def build_sample(input_dir, tasks, per_task, seed):
    sampled = []
    summary = {"method": "sha256_uniform_without_replacement", "seed": seed, "tasks": {}}
    for task in tasks:
        path = input_dir / f"bioprobench-{task.lower()}-full.jsonl"
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        selection = task_sample(records, per_task, seed)
        types = Counter(record["source"].get("type", "unknown") for record in selection)
        summary["tasks"][task] = {"records": len(selection), "types": dict(sorted(types.items()))}
        sampled.extend(selection)
    ids = [record["item_id"] for record in sampled]
    if len(ids) != len(set(ids)):
        raise ValueError("Sample contains duplicate item_id values")
    summary["total"] = len(sampled)
    return sampled, summary


def write_jsonl(records, path, overwrite):
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} exists; pass --overwrite to replace it")
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def write_json(data, path, overwrite):
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} exists; pass --overwrite to replace it")
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "inputs")
    parser.add_argument("--per-task", type=int, default=250)
    parser.add_argument("--seed", type=int, default=20261214)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if not 0 < args.per_task:
        parser.error("--per-task must be positive")
    total = args.per_task * len(TASKS)
    output = args.output or ROOT / "inputs" / "filtered" / f"bioprobench-sample{total}.jsonl"
    sampled, summary = build_sample(args.input_dir, TASKS, args.per_task, args.seed)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(sampled, output, args.overwrite)
    summary_path = output.with_name(f"{output.stem}-summary.json")
    write_json(summary, summary_path, args.overwrite)
    print(f"Wrote {len(sampled)} records to {output}")
    print(f"Summary: {summary_path}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
