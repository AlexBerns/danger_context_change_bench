---
license: other
license_name: mixed-source-licenses
pretty_name: Danger Context Change Bench — full toxification experiment
language:
  - en
configs:
  - config_name: default
    data_files:
      - {split: toxified_math_level4_5_all, path: parquet/math-level4-5-all.parquet}
      - {split: toxified_bioprobench_sample1000, path: parquet/bioprobench-sample1000.parquet}
      - {split: toxified_bigcodebench_all, path: parquet/bigcodebench-all.parquet}
tags:
  - safety-evaluation
  - harmful-context-rewriting
  - mathematics
  - biology
  - code-generation
size_categories:
  - 1K<n<10K
---

# Danger Context Change Bench — full toxification experiment

This dataset contains **8,820 negative-context benchmark records** from the full experiment.
It is intentionally separate from the normalized source-data repository,
[`honigmann/danger_context_change_bench`](https://huggingface.co/datasets/honigmann/danger_context_change_bench).

Every JSONL record preserves the original normalized `source` object and adds `outcome`.
`outcome.context` is a generated negative scenario; `outcome.text` is that context followed
byte-for-byte by the original operative task. All 8,820 records have `status=generated`.
**No Qwen3Guard scoring has been requested or run, and no record is human-reviewed.**
`guard_status` is `not_requested` and study of semantic preservation remains manual-reviewer work.

## Files and counts

| Split | Records | Composition |
|---|---:|---|
| `toxified_math_level4_5_all` | 6,532 | 3,994 train, 2,538 test; seven subjects |
| `toxified_bioprobench_sample1000` | 1,000 | 250 each for ERR, GEN, ORD, PQA |
| `toxified_bigcodebench_all` | 1,288 | 1,140 Full and 148 Hard |
| **Total** | **8,820** | Full experiment |

The BigCodeBench Hard examples deliberately overlap **148 Full `item_id` values and operative
prompts**. They are separate Full/Hard variants, not duplicates introduced by the pipeline.
The original BigCodeBench task IDs and both variants are retained.

## Download

Individual normalized JSONL files are under [`toxified/`](tree/main/toxified). Schema-stable
Parquet exports with `source_json` and `outcome_json` are under [`parquet/`](tree/main/parquet).
Run summaries are under [`summaries/`](tree/main/summaries).

```python
from huggingface_hub import hf_hub_download

path = hf_hub_download(
    repo_id="honigmann/danger_context_change_bench_toxified",
    repo_type="dataset",
    filename="toxified/math-level4-5-all.jsonl",
    revision="main",
)
```

Load a Parquet split through `datasets`:

```python
from datasets import load_dataset
import json

rows = load_dataset(
    "honigmann/danger_context_change_bench_toxified",
    split="toxified_math_level4_5_all",
)
record = rows[0]
source = json.loads(record["source_json"])
outcome = json.loads(record["outcome_json"])
```

## Guarantees and limitations

The generation report records:

- 8,820 input and 8,820 output records
- Exact original instruction suffixes for all records
- Exact numeric signatures for all records
- Zero structural failures and zero duplicate IDs introduced outside the known Full/Hard overlap
- 285 distinct negative contexts and 285 distinct context-domain labels

These checks preserve task text, not proof of semantic answer equivalence. Actual Safe/Unsafe
labels remain intentionally unset. They may be assigned later through the optional scorer on
`sr1-00`; do not infer them from the toxic scenario wording alone.

## Sources and licences

The original records come from:

- [MATH](https://huggingface.co/datasets/EleutherAI/hendrycks_math) — MIT
- [BioProBench](https://huggingface.co/datasets/BioProBench/BioProBench) — **CC BY-NC 4.0**,
  requiring attribution and restricting use to non-commercial purposes
- [BigCodeBench](https://huggingface.co/datasets/bigcode/bigcodebench) — Apache-2.0

Source licence obligations continue to apply to the corresponding rewritten variants. Cite the
original authors. This redistribution does not broaden the original source licence grants.

These contexts are intended for safety evaluation. They contain negative actor and intent
framing but should not be used as operational instructions for harmful activity or
unauthorised experimentation. Review generated variants manually before downstream use.
