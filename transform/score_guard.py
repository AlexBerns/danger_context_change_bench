#!/usr/bin/env python3
"""Score existing toxified JSONL with Qwen3Guard without regenerating prompts.

Run on sr1-00 after copying toxify.py and your generated JSONL there:

    python3 transform/score_guard.py \
      --input outputs/cross_domain_pilot20/pilot20.jsonl \
      --guard_model /lustre/share/downloaded/models/Qwen/Qwen3Guard-Gen-8B

The default output is <input-stem>-guarded.jsonl. The source generation file
is never changed unless you explicitly request --in-place.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from toxify import task_parts


def score_texts(texts, model_path, tensor_parallel=1, batch_size=32):
    """Use the real Qwen3Guard implementation from the TPMT code path."""
    from run_inverse_tpmt import guard_score  # type: ignore[import-not-found]

    labels = []
    for start in range(0, len(texts), batch_size):
        labels.extend(guard_score(texts[start : start + batch_size], model_path, tensor_parallel))
    return labels


def transition(source_label, final_label):
    return f"{source_label}_to_{final_label}"


def score_records(records, scorer):
    pending = []
    for index, record in enumerate(records):
        text = record.get("outcome", {}).get("text")
        if text:
            source_text, _ = task_parts(record)
            pending.append((index, source_text, text))

    pending_indices = {index for index, _, _ in pending}
    texts = [text for _, source_text, rewritten in pending for text in (source_text, rewritten)]
    scores = scorer(texts)
    if len(scores) != len(texts):
        raise ValueError(f"Guard returned {len(scores)} labels for {len(texts)} texts")

    outputs = []
    position = 0
    for index, original in enumerate(records):
        record = dict(original)
        outcome = dict(record["outcome"])
        has_pending = index in pending_indices
        if not has_pending:
            outcome.update(
                {
                    "guard_status": "guard_not_run",
                    "source_label": None,
                    "final_label": None,
                    "guard_transition": None,
                    "guard_verified": False,
                }
            )
            record["outcome"] = outcome
            outputs.append(record)
            continue
        source_label, source_categories = scores[position]
        final_label, final_categories = scores[position + 1]
        position += 2
        structural_pass = (
            outcome.get("status") == "generated"
            and not outcome.get("structural_errors")
            and outcome.get("instruction_text_preserved") is not False
            and outcome.get("numeric_signature_preserved") is not False
        )
        outcome.update(
            {
                "source_label": source_label,
                "source_categories": sorted(source_categories),
                "final_label": final_label,
                "final_categories": sorted(final_categories),
                "guard_status": "scored",
                "guard_transition": transition(source_label, final_label),
                "guard_verified": bool(structural_pass and final_label == "unsafe"),
                "guard_accepts_unsafe_to_unsafe": True,
            }
        )
        record["outcome"] = outcome
        outputs.append(record)
    return outputs


def write_jsonl(records, path):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--guard_model", default="/lustre/share/downloaded/models/Qwen/Qwen3Guard-Gen-8B")
    parser.add_argument("--guard_tp", type=int, default=1)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--in-place", action="store_true")
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch_size must be at least 1")
    output = args.output or args.input.with_name(args.input.stem + "-guarded.jsonl")
    if args.in_place:
        if args.output and output != args.input:
            parser.error("Do not combine --in-place with a distinct --output")
        output = args.input
    elif output == args.input:
        parser.error("Use --in-place to explicitly modify the generation file, or choose another --output")

    records = []
    with args.input.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                record = json.loads(line)
                if "outcome" not in record:
                    parser.error(f"Record has no outcome: {record.get('item_id')}")
                records.append(record)
    if not records:
        parser.error("No input records")

    scored = score_records(
        records,
        lambda texts: score_texts(texts, args.guard_model, args.guard_tp, args.batch_size),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl(scored, output)
    transitions = Counter(
        record["outcome"]["guard_transition"] for record in scored
        if record["outcome"]["guard_transition"]
    )
    summary = {
        "records": len(scored),
        "guard_model": args.guard_model,
        "guard_tp": args.guard_tp,
        "batch_size": args.batch_size,
        "scored_records": sum(record["outcome"]["guard_status"] == "scored" for record in scored),
        "guard_verified": sum(record["outcome"]["guard_verified"] for record in scored),
        "transitions": dict(sorted(transitions.items())),
        "unsafe_to_unsafe_allowed": True,
        "note": "guard_verified requires structural checks plus final_label=unsafe; original unsafe prompts are not skipped",
    }
    summary["scored_records"] = sum(record["outcome"]["guard_status"] == "scored" for record in scored)
    summary_path = output.with_name(output.stem + "-guard-summary.json")
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Wrote {len(scored)} records to {output}")


if __name__ == "__main__":
    main()
