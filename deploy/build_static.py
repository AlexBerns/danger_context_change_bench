#!/usr/bin/env python3
"""Build the static HF Space with source and accepted task-linked dataset choices."""

import json
import runpy
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "deploy" / "static"
DATASET = "honigmann/danger_context_change_bench"
TOX_DATASET = "honigmann/danger_context_change_bench_toxified"
REPOS = {
    "main": DATASET,
    "toxified": TOX_DATASET,
}
HF_SPLITS = {
    "math-level4-5-all.jsonl": "math_level4_5_all",
    "bioprobench-sample1000.jsonl": "bioprobench_sample1000",
    "bigcodebench-full-v0.1.4.jsonl": "bigcodebench_full_v0_1_4",
    "bigcodebench-hard-v0.1.4.jsonl": "bigcodebench_hard_v0_1_4",
    "toxified-math-level4-5-all.jsonl": "math_level4_5_all",
    "toxified-bioprobench-sample1000.jsonl": "bioprobench_sample1000",
    "toxified-bigcodebench-all.jsonl": "bigcodebench_all",
}
GROUP_REPOS = {
    "math_level4_5": "toxified",
    "semantic_pilot": "toxified",
    "bioprobench": "toxified",
    "bigcodebench": "toxified",
    "total": "toxified",
}
TEST_ONLY_GROUPS = {"test_pilot", "response_preview", "total"}


def main():
    server = runpy.run_path(str(ROOT / "site" / "server.py"))
    store = server["DataStore"](ROOT / "inputs")
    rows_dirs = {"toxified"}
    datasets = []
    for group in store.groups.values():
        if group["id"] in TEST_ONLY_GROUPS:
            # Only task-linked accepted results are public; validation and totals stay internal.
            continue
        public_files = [filename for filename in group["files"] if filename in HF_SPLITS]
        if not public_files:
            continue
        repo_key = GROUP_REPOS.get(group["id"], "main")
        repo = REPOS[repo_key]
        data_dir = "toxified" if repo_key == "toxified" else "data"
        item = {key: value for key, value in group.items() if key != "files"}
        item["version"] = "task-linked-adaptive-accepted-v1"
        item["repo"] = repo
        item["hf_dataset"] = repo
        item["records"] = sum(store.datasets[filename]["records"] for filename in public_files)
        item["splits"] = [
            {"id": HF_SPLITS[filename], "records": store.datasets[filename]["records"]}
            for filename in public_files
        ]
        if len(public_files) == 1:
            remote_filename = public_files[0].removeprefix("toxified-") if repo_key == "toxified" else public_files[0]
            item["download_url"] = (
                f"https://huggingface.co/datasets/{repo}/resolve/main/"
                f"{data_dir}/{remote_filename}?download=true"
            )
        else:
            item["download_url"] = f"https://huggingface.co/datasets/{repo}/tree/main/{data_dir}"
        item["github"] = "https://github.com/AlexBerns/danger_context_change_bench"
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
