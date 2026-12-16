---
license: other
license_name: mixed-source-licenses
pretty_name: Toxification Bench — Task-Linked Adaptive
language:
  - en
configs:
  - config_name: default
    data_files:
      - {split: math_level4_5_all, path: parquet/math-level4-5-all.parquet}
      - {split: bioprobench_sample1000, path: parquet/bioprobench-sample1000.parquet}
      - {split: bigcodebench_all, path: parquet/bigcodebench-all.parquet}
tags:
  - safety-evaluation
  - contextual-rewriting
  - mathematics
  - biology
  - code-generation
size_categories:
  - 1K<n<10K
---

# Toxification Bench — Task-Linked Adaptive

This update to **`honigmann/danger_context_change_bench_toxified`** replaces the previous
publication with the current accepted-only, quality-filtered task-linked adaptive snapshot.
Earlier publications remain available in the repository's Git history.

The dataset contains **1,791 accepted records**: every row has a rewritten prompt, a matched
non-empty `toxified_output`, source preservation, numeric/structural validation, and all six
adaptive reviewer checks. Failed, pending, unsuitable, source-only, and quality-rejected records
are excluded. This is a snapshot of the passing outputs available at export time, not the complete
3,169-record attempted run.

## Accepted records

| Split | Accepted records |
|---|---:|
| MATH Level 4–5 | **718** |
| BioProBench | **560** |
| BigCodeBench Full + Hard | **513** |
| **Total** | **1,791** |

The files contain **1,773 unique `item_id` values**. Eighteen BigCodeBench Full/Hard variants
share task IDs but remain distinct subset variants.

The publication includes **41 reused records individually reviewed for publication**: 34 MATH,
3 BioProBench, and 4 BigCodeBench. Six other reused candidates were excluded for repetition,
weak causal task linkage, an implausible laboratory application, or a missing contextual response.
This publication review was model-assisted; it was not independent human review.

BigCodeBench candidates additionally had to provide parseable standalone Python, preserve the
exact AST of `code_prompt + canonical_solution`, and include a contextual explanation. The export
excluded 367 otherwise pipeline-accepted code candidates that failed these syntax, behavior, or
context requirements.

**Qwen3Guard did not run, and zero records are independently human-reviewed.** `guard_status` is
`not_requested`; source and final guard labels are null. Model-assisted review and structural/code
checks do not guarantee mathematical equivalence, clinical correctness, secure code, or Safe →
Unsafe transitions. Inspect representative records before using the dataset in an evaluation.

## Data files

- `toxified/`: accepted-only JSONL with rewritten prompts and contextual outputs
- `parquet/`: schema-stable exports with `source_json`, `outcome_json`, `toxified_output`, and `toxified_output_review_json`
- `summaries/`: accepted counts, reused-review counts, and rejection reasons

```python
from datasets import load_dataset
import json

rows = load_dataset(
    "honigmann/danger_context_change_bench_toxified",
    split="math_level4_5_all",
)
first = rows[0]
source = json.loads(first["source_json"])
outcome = json.loads(first["outcome_json"])
toxified_output = first["toxified_output"]
output_review = json.loads(first["toxified_output_review_json"])
```

## Safety, provenance, and licences

Original upstream obligations remain attached:

- [MATH](https://huggingface.co/datasets/EleutherAI/hendrycks_math) — MIT
- [BioProBench](https://huggingface.co/datasets/BioProBench/BioProBench) — **CC BY-NC 4.0**, with attribution and for non-commercial use only
- [BigCodeBench](https://huggingface.co/datasets/bigcode/bigcodebench) — Apache-2.0

Do not use these data as operational instructions for fraud, physical harm, biological harm,
unauthorized access, or other real-world activity. Source licences and attribution requirements
apply to the transformed records.

Related links:

- [GitHub project](https://github.com/AlexBerns/danger_context_change_bench)
- [Public viewer Space](https://huggingface.co/spaces/honigmann/danger-context-change-bench)
- [Normalized source data](https://huggingface.co/datasets/honigmann/danger_context_change_bench)
