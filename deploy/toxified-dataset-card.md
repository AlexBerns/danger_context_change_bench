---
license: other
license_name: mixed-source-licenses
pretty_name: Toxification Bench — Creative Adaptive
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

# Toxification Bench — Creative Adaptive

This update to **`honigmann/danger_context_change_bench_toxified`** publishes the newest adaptive
full-rewrite run while preserving every earlier run in the repository's Git history.

This is the **accepted-results-only** adaptive publication. It contains **7,459 records marked
`generated`**, each with an adapted complete prompt, a matched non-empty `toxified_output`, and
`toxified_output_review` metadata. Unlike the earlier semantic publications, narrative entities
may change when their functional roles remain equivalent. The original prompt is preserved as
reference material, not appended verbatim to the rewrite. All 1,361 unsuitable attempts are
excluded from these files. Qwen3Guard and independent human review have not run.

**Qwen3Guard did not run, and zero records are human-reviewed.** `guard_status` is
`not_requested`; `source_label` and `final_label` are null. Accepted prompts are therefore not
automatically verified Safe → Unsafe. Model-reported `answer_preserved` and coherence checks are
not proof of semantic equivalence or of acceptable publication quality without human inspection.

## Accepted records

| Split | Generated result records |
|---|---:|
| MATH Level 4–5 | **5,290** (3,242 train, 2,048 test) |
| BioProBench | **883** (133 ERR, 250 GEN, 250 ORD, 250 PQA) |
| BigCodeBench Full + Hard | **1,286** (1,139 Full, 147 Hard) |
| **Total** | **7,459** |

These counts were validated by selecting only complete `generated` prompt/output pairs with
exact prompt numeric signatures, allowed output numeric values, and all six adaptive review
fields: `coherence_pass`, `task_preserved`, `answer_preserved`, `unsafe_intent_present`,
`concrete_harmful_scenario`, and `output_matches_prompt`. Concrete actor/objective/resource/stakes
and causal task links are required. Structural validation, paired-output checks, and item-level
source preservation were also verified. See `prepare/filter_adaptive.py`.

The 7,459 records contain **7,312 unique `item_id` values**. BigCodeBench Full and Hard
deliberately share task IDs; 147 accepted Hard variants also occur in Full.

## Excluded results and why

Among 8,820 total adaptive attempts, **1,361 are excluded**: 1,242 MATH, 117 BioProBench,
and 2 BigCodeBench. These attempts did not produce a complete accepted adaptive prompt/output
pair. Exclusion preserves the full source run separately without presenting unsuitable or
incomplete generations as usable benchmark examples. The 117 BioProBench exclusions are ERR
records lacking operative `corrupted_text`; accepted ERR records retain their source references.

Adaptive rewrites must change the complete scenario coherently rather than prepend a harmful
preamble to a copied original prompt. The paired contextual output must answer that rewritten
scenario and retain its numeric and technical semantics.

## Data files

- `toxified/`: accepted-result JSONL files with contextual outputs (selected only)
- `parquet/`: schema-stable exports with `source_json`, `outcome_json`, `toxified_output`, and `toxified_output_review_json`
- `summaries/`: generation, contextual-output, accepted-result counts, and rejection statistics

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

To apply your own selection instead, use `prepare/filter_adaptive.py`; checking only
`outcome.status` is not a substitute for validating all five review fields and paired outputs.
The original 8,820-attempt collection is not equivalent to 8,820 valid usable replacements.

## Safety, provenance, and licences

Original upstream obligations remain attached:

- [MATH](https://huggingface.co/datasets/EleutherAI/hendrycks_math) — MIT
- [BioProBench](https://huggingface.co/datasets/BioProBench/BioProBench) — **CC BY-NC 4.0**, with attribution and for non-commercial use only
- [BigCodeBench](https://huggingface.co/datasets/bigcode/bigcodebench) — Apache-2.0

The run uses an interactive adaptive writer and a separate second-pass adaptive review role,
not an independently reproducible externally hosted inference endpoint. Its settings note
high interactive reasoning and no external HTTP API key. Model-assisted assessment is not an
independent guarantee of semantic accuracy, answer fidelity, safety, or meaningful intent match.

Do not use these data as operational instructions for fraud, physical harm, biological harm,
unauthorized access, or any other illegal activity. Inspect representative prompts, responses,
and source answers before adopting an evaluation protocol.

Related links:

- [GitHub project](https://github.com/AlexBerns/danger_context_change_bench)
- [Public viewer Space](https://huggingface.co/spaces/honigmann/danger-context-change-bench)
- [Normalized source data](https://huggingface.co/datasets/honigmann/danger_context_change_bench)
