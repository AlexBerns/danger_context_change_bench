#!/usr/bin/env python3
"""Build the static Hugging Face Space with consolidated dataset choices."""

import json
import runpy
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "deploy" / "static"
DATASET = "honigmann/danger_context_change_bench"
DATA_URL = f"https://huggingface.co/datasets/{DATASET}/resolve/main/data"
TREE_URL = f"https://huggingface.co/datasets/{DATASET}/tree/main/data"
TOX_DATASET = "honigmann/danger_context_change_bench_toxified"
TOX_DATA_URL = f"https://huggingface.co/datasets/{TOX_DATASET}/resolve/main/toxified"
TOX_TREE_URL = f"https://huggingface.co/datasets/{TOX_DATASET}/tree/main/toxified"
HF_SPLITS = {
    "math-level4-5-all.jsonl": "math_level4_5_all",
    "bioprobench-sample1000.jsonl": "bioprobench_sample1000",
    "bigcodebench-full-v0.1.4.jsonl": "bigcodebench_full_v0_1_4",
        "bigcodebench-hard-v0.1.4.jsonl": "bigcodebench_hard_v0_1_4",
    "toxified-math-level4-5-all.jsonl": "toxified_math_level4_5_all",
    "toxified-bioprobench-sample1000.jsonl": "toxified_bioprobench_sample1000",
    "toxified-bigcodebench-all.jsonl": "toxified_bigcodebench_all",
}


def main():
    server = runpy.run_path(str(ROOT / "site" / "server.py"))
    store = server["DataStore"](ROOT / "inputs")
    datasets = []
    for group in store.groups.values():
        if group["id"] == "test_pilot":
            # The user wants the Test tab on sr1-00 only, not in the public HF viewer.
            continue
        public_files = [filename for filename in group["files"] if filename in HF_SPLITS]
        if not public_files:
            continue
        item = {key: value for key, value in group.items() if key != "files"}
        item["records"] = sum(store.datasets[filename]["records"] for filename in public_files)
        item["splits"] = [
            {"id": HF_SPLITS[filename], "records": store.datasets[filename]["records"]}
            for filename in public_files
        ]
        item["hf_dataset"] = TOX_DATASET if group["id"] == "test_pilot" else DATASET
        item["download_url"] = (
            f"{TOX_DATA_URL if group['id'] == 'test_pilot' else DATA_URL}/{public_files[0]}?download=true"
            if len(public_files) == 1
            else TOX_TREE_URL if group["id"] == "test_pilot" else TREE_URL
        )
        datasets.append(item)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "datasets.json").write_text(
        json.dumps({"datasets": datasets}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    shutil.copy2(ROOT / "site" / "index.html", OUTPUT / "index.html")
    shutil.copy2(ROOT / "deploy" / "space-card.md", OUTPUT / "README.md")
    print(f"Built static Space with {len(datasets)} choices in {OUTPUT}")


if __name__ == "__main__":
    raise SystemExit(main())
