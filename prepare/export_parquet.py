#!/usr/bin/env python3
"""Export normalized JSONL files as schema-stable Parquet files for dataset browsing.

The heterogeneous original record is serialized into source_json. This preserves mixed
BioProBench values without forcing them into a single Arrow type.
"""

import argparse
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = pa.schema(
    [
        ("item_id", pa.string()),
        ("benchmark", pa.string()),
        ("subset", pa.string()),
        ("split", pa.string()),
        ("source_index", pa.int64()),
        ("source_json", pa.string()),
        ("outcome_json", pa.string()),
        ("toxified_output", pa.string()),
        ("toxified_output_review_json", pa.string()),
    ]
)


def batch_records(handle):
    batch = []
    for line in handle:
        record = json.loads(line)
        source = record.pop("source")
        outcome = record.pop("outcome", None)
        record["source_json"] = json.dumps(source, ensure_ascii=False)
        record["outcome_json"] = (
            json.dumps(outcome, ensure_ascii=False) if outcome is not None else None
        )
        output_review = record.pop("toxified_output_review", None)
        record["toxified_output_review_json"] = (
            json.dumps(output_review, ensure_ascii=False) if output_review is not None else None
        )
        batch.append(record)
        if len(batch) == 1000:
            yield pa.RecordBatch.from_pylist(batch, schema=SCHEMA)
            batch = []
    if batch:
        yield pa.RecordBatch.from_pylist(batch, schema=SCHEMA)


def export_file(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".parquet.tmp")
    with source.open(encoding="utf-8") as handle:
        with pq.ParquetWriter(temporary, SCHEMA, compression="zstd") as writer:
            for batch in batch_records(handle):
                writer.write_batch(batch)
    temporary.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=ROOT / "inputs")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "exports" / "parquet")
    args = parser.parse_args()
    sources = sorted(args.input_dir.glob("*.jsonl"))
    if not sources:
        parser.error(f"No JSONL files found in {args.input_dir}")
    for source in sources:
        destination = args.output_dir / f"{source.stem}.parquet"
        export_file(source, destination)
        print(f"{source.name} -> {destination}")


if __name__ == "__main__":
    main()
