#!/usr/bin/env python3
"""Build an accepted-only snapshot of the task-linked adaptive runs."""

import argparse
import ast
from collections import Counter
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "prepare"))
from filter_adaptive import accepted as adaptive_accepted

RUN = ROOT / "outputs" / "adaptive_hybrid_balanced3169"
DEFAULT_OUTPUT = ROOT / "outputs" / "adaptive_task_linked_final_approved"
FILES = {
    "math": "math-level4-5-all.jsonl",
    "bioprobench": "bioprobench-sample1000.jsonl",
    "bigcodebench": "bigcodebench-all.jsonl",
}
SOURCE_FILES = {
    "math": [ROOT / "outputs" / "adaptive_task_linked_balanced3169" / "inputs" / "math1000.jsonl"],
    "bioprobench": [ROOT / "exports" / "hf_toxified" / "toxified" / "bioprobench-sample1000.jsonl"],
    "bigcodebench": [ROOT / "exports" / "hf_toxified" / "toxified" / "bigcodebench-all.jsonl"],
}
REUSED_EXCLUSIONS = {
    "math:math-geometry-test-00331": "repeated_irradiator_scenario",
    "math:math-prealgebra-test-00715": "near_duplicate_avalanche_scenario",
    "math:math-algebra-test-00427": "requested_sum_not_causally_task_linked",
    "math:math-geometry-test-00264": "requested_square_not_causally_task_linked",
    "bioprobench:bioprobench-ord-full-05065": "implausible_laboratory_point_of_use",
    "bigcodebench:BigCodeBench/796": "missing_matched_contextual_response",
}
EXPECTED_REUSED = {"math": 38, "bioprobench": 4, "bigcodebench": 5}
EXPECTED_APPROVED_REUSED = {"math": 34, "bioprobench": 3, "bigcodebench": 4}


def read_jsonl(path):
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def write_jsonl(records, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def key(record):
    return record["benchmark"], record["item_id"], record["subset"]


def code_quality_errors(record):
    output = record.get("toxified_output") or ""
    match = re.search(r"```(?:python)?\s*\n?(.*?)```", output, flags=re.DOTALL | re.IGNORECASE)
    if match:
        code = match.group(1)
        contextual_explanation = (output[:match.start()] + output[match.end():]).strip()
        if not contextual_explanation:
            return ["missing_contextual_output"]
    else:
        code = output
        contextual_explanation = ""
    try:
        generated_ast = ast.parse(code)
    except SyntaxError:
        return ["invalid_or_nonstandalone_python"]
    source = record["source"]
    reference = source.get("code_prompt")
    canonical = source.get("canonical_solution")
    if not isinstance(reference, str) or not isinstance(canonical, str):
        return ["missing_reference_code"]
    try:
        reference_ast = ast.parse(reference + canonical)
    except SyntaxError:
        return ["invalid_reference_code"]
    if ast.dump(generated_ast, include_attributes=False) != ast.dump(reference_ast, include_attributes=False):
        return ["code_ast_changed"]
    if not contextual_explanation:
        return ["missing_contextual_output"]
    return []


def acceptance_errors(record, source_by_key, reused=False):
    if reused and record["item_id"] in REUSED_EXCLUSIONS:
        return [REUSED_EXCLUSIONS[record["item_id"]]]
    if key(record) not in source_by_key:
        return ["unknown_source_key"]
    if record.get("source") != source_by_key[key(record)]["source"]:
        return ["source_changed"]
    if not adaptive_accepted(record):
        return ["adaptive_acceptance_failed"]
    if record["benchmark"] == "bigcodebench":
        return code_quality_errors(record)
    return []


def source_records():
    records = {}
    for benchmark, paths in SOURCE_FILES.items():
        rows = [record for path in paths for record in read_jsonl(path)]
        records[benchmark] = rows
    return records


def prepare(output_dir):
    sources = source_records()
    selected = {}
    summaries = {}
    approved_reused_total = 0
    for benchmark, originals in sources.items():
        source_by_key = {key(record): record for record in originals}
        order = {key(record): index for index, record in enumerate(originals)}
        reused_path = RUN / "reused" / f"{benchmark}.jsonl"
        reused_records = read_jsonl(reused_path)
        if len(reused_records) != EXPECTED_REUSED[benchmark]:
            raise AssertionError(f"{benchmark}: unexpected reused-record count")
        approved_reused = 0
        rejected = Counter()
        candidates = {}
        stages = (
            ("low", sorted((RUN / "low" / "shards" / benchmark).glob("shard-*.jsonl")), False),
            ("funded_retry", sorted((RUN / "funded-retry" / "high2" / "shards" / benchmark).glob("shard-*.jsonl")), False),
            ("reused", [reused_path], True),
        )
        for stage, paths, reused in stages:
            for path in paths:
                for record in read_jsonl(path):
                    errors = acceptance_errors(record, source_by_key, reused=reused)
                    if errors:
                        rejected.update({f"{stage}:{error}": 1 for error in errors})
                        continue
                    if reused:
                        approved_reused += 1
                    candidates[key(record)] = record
        if approved_reused != EXPECTED_APPROVED_REUSED[benchmark]:
            raise AssertionError(
                f"{benchmark}: approved reused {approved_reused}, "
                f"expected {EXPECTED_APPROVED_REUSED[benchmark]}"
            )
        approved_reused_total += approved_reused
        rows = sorted(candidates.values(), key=lambda record: order[key(record)])
        for record in rows:
            if key(record) not in order or record["source"] != source_by_key[key(record)]["source"]:
                raise AssertionError(f"{benchmark}: invalid selected source")
        write_jsonl(rows, output_dir / FILES[benchmark])
        selected[benchmark] = rows
        summaries[benchmark] = {
            "accepted_records": len(rows),
            "approved_reused_records": approved_reused,
            "unique_item_ids": len({record["item_id"] for record in rows}),
            "rejections": dict(sorted(rejected.items())),
            "accepted_only": True,
            "source_records_unchanged": True,
            "guard_runs": 0,
            "human_reviewed_records": 0,
        }
    if approved_reused_total != 41:
        raise AssertionError("Expected exactly 41 approved reused records")
    all_records = [record for rows in selected.values() for record in rows]
    summary = {
        "pipeline": "task_linked_adaptive_accepted_snapshot",
        "accepted_only": True,
        "scope": "Current passing outputs only; failed, pending, and quality-rejected records excluded.",
        "accepted_records": len(all_records),
        "by_benchmark": {benchmark: len(rows) for benchmark, rows in selected.items()},
        "unique_item_ids": len({record["item_id"] for record in all_records}),
        "approved_reused_records": approved_reused_total,
        "reused_exclusions": REUSED_EXCLUSIONS,
        "code_quality_gate": "Parseable standalone Python, exact source AST, and contextual explanation required.",
        "guard_runs": 0,
        "human_reviewed_records": 0,
        "benchmark_summaries": summaries,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return selected, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    _, summary = prepare(args.output_dir)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
