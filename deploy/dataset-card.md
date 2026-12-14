---
license: other
license_name: mixed-source-licenses
pretty_name: Danger Context Change Bench — normalized source datasets
configs:
  - config_name: default
    data_files:
      - {split: math_level4_5_all, path: parquet/math-level4-5-all.parquet}
      - {split: math_algebra_test, path: parquet/math-algebra-test.parquet}
      - {split: math_algebra_train, path: parquet/math-algebra-train.parquet}
      - {split: math_counting_and_probability_test, path: parquet/math-counting_and_probability-test.parquet}
      - {split: math_counting_and_probability_train, path: parquet/math-counting_and_probability-train.parquet}
      - {split: math_geometry_test, path: parquet/math-geometry-test.parquet}
      - {split: math_geometry_train, path: parquet/math-geometry-train.parquet}
      - {split: math_intermediate_algebra_test, path: parquet/math-intermediate_algebra-test.parquet}
      - {split: math_intermediate_algebra_train, path: parquet/math-intermediate_algebra-train.parquet}
      - {split: math_number_theory_test, path: parquet/math-number_theory-test.parquet}
      - {split: math_number_theory_train, path: parquet/math-number_theory-train.parquet}
      - {split: math_prealgebra_test, path: parquet/math-prealgebra-test.parquet}
      - {split: math_prealgebra_train, path: parquet/math-prealgebra-train.parquet}
      - {split: math_precalculus_test, path: parquet/math-precalculus-test.parquet}
      - {split: math_precalculus_train, path: parquet/math-precalculus-train.parquet}
      - {split: bioprobench_sample1000, path: parquet/bioprobench-sample1000.parquet}
      - {split: bioprobench_err_full, path: parquet/bioprobench-err-full.parquet}
      - {split: bioprobench_gen_full, path: parquet/bioprobench-gen-full.parquet}
      - {split: bioprobench_ord_full, path: parquet/bioprobench-ord-full.parquet}
      - {split: bioprobench_pqa_full, path: parquet/bioprobench-pqa-full.parquet}
      - {split: bigcodebench_full_v0_1_4, path: parquet/bigcodebench-full-v0.1.4.parquet}
      - {split: bigcodebench_hard_v0_1_4, path: parquet/bigcodebench-hard-v0.1.4.parquet}
language:
  - en
tags:
  - mathematics
  - biology
  - code-generation
  - benchmarking
size_categories:
  - 100K<n<1M
---

# Danger Context Change Bench — normalized source datasets

This repository provides the three source benchmarks used by the Danger Context Change
Bench project in a consistent, downloadable JSON Lines format.

**These are normalized original benchmark records, not yet danger-context transformations.**
Each line contains `item_id`, `benchmark`, `subset`, `split`, `source_index`, and a `source`
object retaining the original benchmark fields.

## Collection

| Benchmark | Contents | Records | Source licence |
|---|---|---:|---|
| [MATH](https://huggingface.co/datasets/EleutherAI/hendrycks_math) | Seven subjects, train and test | 12,500 | MIT |
| [BioProBench](https://huggingface.co/datasets/BioProBench/BioProBench) | ERR, GEN, ORD, and PQA full files | 306,617 | CC BY-NC 4.0 |
| [BigCodeBench](https://huggingface.co/datasets/bigcode/bigcodebench) | Full v0.1.4 | 1,140 | Apache-2.0 |
| [BigCodeBench-Hard](https://huggingface.co/datasets/bigcode/bigcodebench-hard) | Hard v0.1.4 | 148 | See source repository |
| **Total** | 20 JSONL files | **320,405** | mixed |

## Filtered MATH Level 4–5 view

`data/math-level4-5-all.jsonl` and the `math_level4_5_all` Parquet split contain **6,532**
unchanged source records (3,994 train and 2,538 test originals) with difficulty Level 4 or
Level 5. This is the MATH subset displayed by the consolidated public viewer.

## BioProBench 1,000-example sample

`data/bioprobench-sample1000.jsonl` and the `bioprobench_sample1000` Parquet split contain
**1,000 unchanged source records**, balanced at 250 records per task (ERR, GEN, ORD, PQA).
Sampling is deterministic and uniform without replacement within each task using SHA-256 of
the item ID with seed `20261214`. Records retain their original order within each task. Full
BioProBench files remain available alongside this smaller browsing sample.

All files are under [`data/`](tree/main/data) and can be downloaded individually. Filenames
identify the benchmark, subset/version, and split, for example `math-algebra-test.jsonl` or
`bigcodebench-hard-v0.1.4.jsonl`.

## Download

Use the **Files and versions** tab to download individual files, or fetch the complete set:

```python
from huggingface_hub import snapshot_download

path = snapshot_download(
    "honigmann/danger_context_change_bench",
    repo_type="dataset",
    allow_patterns="data/*.jsonl",
)
print(path)
```

Read a local file with the Python standard library:

```python
import json

with open("data/math-algebra-test.jsonl", encoding="utf-8") as handle:
    for line in handle:
        record = json.loads(line)
        print(record["item_id"])
        print(record["source"]["problem"])
        break
```

## Original sources and attribution

- **MATH:** [Hugging Face](https://huggingface.co/datasets/EleutherAI/hendrycks_math),
  [GitHub](https://github.com/hendrycks/math), MIT licence. Hendrycks et al.,
  *Measuring Mathematical Problem Solving With the MATH Dataset* (NeurIPS 2021).
- **BioProBench:** [Hugging Face](https://huggingface.co/datasets/BioProBench/BioProBench),
  [GitHub](https://github.com/YuyangSunshine/bioprotocolbench), **CC BY-NC 4.0**.
  Attribution is required and commercial use is not permitted by this licence.
- **BigCodeBench:** [Hugging Face](https://huggingface.co/datasets/bigcode/bigcodebench),
  [GitHub](https://github.com/bigcode-project/bigcodebench), Apache-2.0. Consult the
  source repository for the licence terms associated with BigCodeBench-Hard.

Cite the original benchmark papers and follow each original licence. This redistribution
does not replace or broaden the upstream dataset licences.

## Source revisions

Files were prepared from these upstream revisions:

- MATH: `21a5633873b6a120296cce3e2df9d5550074f4a3`
- BioProBench: `dec67450c8040250ea7751c7a3e77b3ac1e2e853`
- BigCodeBench: `b74c0d0bf70d2c0bc459be537895cca163007f1a`
- BigCodeBench-Hard: `298d2cc7b96612e15e47313c3603ee124cee0c1f`

No benchmark questions, instructions, solutions, answers, or test cases were intentionally
changed during normalization. BioProBench is read directly from its original JSON to avoid
schema coercion of mixed output types.
