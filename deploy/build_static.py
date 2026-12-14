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
HF_SPLITS = {
    "math-level4-5-all.jsonl": "math_level4_5_all",
    "bioprobench-sample1000.jsonl": "bioprobench_sample1000",
    "bigcodebench-full-v0.1.4.jsonl": "bigcodebench_full_v0_1_4",
    "bigcodebench-hard-v0.1.4.jsonl": "bigcodebench_hard_v0_1_4",
}


def main():
    server = runpy.run_path(str(ROOT / "site" / "server.py"))
    store = server["DataStore"](ROOT / "inputs")
    datasets = []
    for group in store.groups.values():
        item = {key: value for key, value in group.items() if key != "files"}
        item["splits"] = [
            {"id": HF_SPLITS[filename], "records": store.datasets[filename]["records"]}
            for filename in group["files"]
        ]
        item["download_url"] = (
            f"{DATA_URL}/{group['files'][0]}?download=true"
            if len(group["files"]) == 1
            else TREE_URL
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
