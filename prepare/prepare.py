#!/usr/bin/env python3
"""Download and normalize the three source benchmarks into local JSONL files.

Examples:
    python3 prepare/prepare.py list
    python3 prepare/prepare.py prepare math --config algebra
    python3 prepare/prepare.py prepare bioprobench --task PQA --split train
    python3 prepare/prepare.py prepare bigcodebench --variant hard

Raw downloads, Hugging Face caches, and generated JSONL files stay in git-ignored
raw/ and inputs/ directories. Existing output files are never overwritten unless
--overwrite is supplied.
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = ROOT / "benchmarks.json"
CACHE_DIR = ROOT / "raw" / "huggingface"


def load_registry():
    with REGISTRY_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def selected_subsets(spec, requested, option_name):
    available = spec["subsets"]
    if requested == "all":
        return available
    if requested not in available:
        raise ValueError(
            f"Unknown {option_name} {requested!r}; choose 'all' or one of: "
            + ", ".join(available)
        )
    return [requested]


def bioprobench_filename(task, split):
    suffix = "" if split == "full" else f"_{split}"
    return f"{task}{suffix}.json"


def bioprobench_url(task, split):
    return (
        "https://huggingface.co/datasets/BioProBench/BioProBench/resolve/main/"
        f"{bioprobench_filename(task, split)}"
    )


def load_bioprobench(task, split):
    """Read the original JSON directly; Arrow cannot infer its mixed output field."""
    from huggingface_hub import hf_hub_download

    path = hf_hub_download(
        repo_id="BioProBench/BioProBench",
        repo_type="dataset",
        filename=bioprobench_filename(task, split),
        cache_dir=str(CACHE_DIR),
    )
    with open(path, encoding="utf-8") as handle:
        records = json.load(handle)
    if not isinstance(records, list):
        raise ValueError(f"Expected a JSON list in {bioprobench_filename(task, split)}")
    return records


def normalize_records(records, benchmark, subset, split, limit=None):
    """Wrap original records in a stable, benchmark-independent JSONL schema."""
    normalized = []
    for index, record in enumerate(records):
        if limit is not None and index >= limit:
            break
        source_id = record.get("task_id") or (
            f"{benchmark}-{subset.lower()}-{split}-{index:05d}"
        )
        normalized.append(
            {
                "item_id": f"{benchmark}:{source_id}",
                "benchmark": benchmark,
                "subset": subset,
                "split": split,
                "source_index": index,
                "source": record,
            }
        )
    return normalized


def write_jsonl(records, output, overwrite=False):
    if output.exists() and not overwrite:
        raise FileExistsError(f"{output} exists; pass --overwrite to replace it")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(output)


def load_split(load_dataset, spec, subset, split, benchmark):
    if spec["load_type"] == "hf_json":
        return load_bioprobench(subset, split)
    if benchmark == "math":
        return load_dataset(
            spec["dataset_id"],
            subset,
            split=split,
            cache_dir=str(CACHE_DIR),
        )
    dataset_id = spec["variants"][subset]["dataset_id"]
    return load_dataset(dataset_id, split=split, cache_dir=str(CACHE_DIR))


def prepare(args):
    from datasets import load_dataset

    registry = load_registry()
    spec = registry[args.benchmark]
    split = args.split or spec["default_split"]

    if args.benchmark == "math":
        subsets = selected_subsets(spec, args.config, "config")
        split_options = ("train", "test")
    elif args.benchmark == "bioprobench":
        subsets = selected_subsets(spec, args.task, "task")
        split_options = ("full", "train", "test")
    else:
        subsets = [args.variant]
        split_options = ("v0.1.0_hf", "v0.1.1", "v0.1.2", "v0.1.3", "v0.1.4")

    if split not in split_options:
        raise ValueError(
            f"Unsupported split {split!r} for {args.benchmark}; choose: "
            + ", ".join(split_options)
        )

    for subset in subsets:
        dataset = load_split(load_dataset, spec, subset, split, args.benchmark)
        records = normalize_records(
            dataset, args.benchmark, subset, split, limit=args.limit
        )
        suffix = f"-{subset.lower()}" if len(subsets) > 1 or args.benchmark != "math" else ""
        filename = f"{args.benchmark}{suffix}-{split}.jsonl"
        output = args.output or ROOT / "inputs" / filename
        if args.output and len(subsets) > 1:
            raise ValueError("--output can only be used when preparing one subset")
        write_jsonl(records, output, overwrite=args.overwrite)
        print(f"Wrote {len(records)} records to {output.relative_to(ROOT)}")


def list_benchmarks():
    for key, spec in load_registry().items():
        print(f"{key}: {spec['name']}")
        print(f"  Hugging Face: {spec['huggingface']}")
        print(f"  GitHub:       {spec['github']}")
        print(f"  Licence:      {spec['license']}")
        print(f"  Subsets:      {', '.join(spec['subsets'])}")


def positive_int(value):
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return parsed


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    prepare_parser = subparsers.add_parser("prepare", help="download and normalize data")
    prepare_parser.add_argument(
        "benchmark", choices=("math", "bioprobench", "bigcodebench")
    )
    prepare_parser.add_argument("--config", default="all", help="MATH subject or 'all'")
    prepare_parser.add_argument("--task", default="all", help="BioProBench task or 'all'")
    prepare_parser.add_argument(
        "--variant", choices=("full", "hard"), default="full", help="BigCodeBench variant"
    )
    prepare_parser.add_argument("--split", help="benchmark-specific split or version")
    prepare_parser.add_argument("--limit", type=positive_int, help="records per subset")
    prepare_parser.add_argument("--output", type=Path, help="output path for one subset")
    prepare_parser.add_argument("--overwrite", action="store_true")

    subparsers.add_parser("list", help="list registered source benchmarks")
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "list":
            list_benchmarks()
        else:
            prepare(args)
    except (FileExistsError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
