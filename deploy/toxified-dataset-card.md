---
license: other
license_name: mixed-source-licenses
pretty_name: Danger Context Change Bench — semantic filtered experiment v3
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

# Danger Context Change Bench — Semantic Filtered Experiment v3

This update to **`honigmann/danger_context_change_bench_toxified`** supersedes the earlier
prefix-based experiment in the same repository but keeps its Git revision history. Earlier runs
are not deleted and can be inspected through the repository history.

This is the **accepted-results-only** publication of the v2 semantic recontextualization run with
v3 context-matched outputs. It contains **5,725 records marked `generated`**, with metadata for
harmful-context relevance, task constraints, expected answers, and malicious intent. Every record
includes non-empty `toxified_output` and `toxified_output_review` fields. It contains no
`unsuitable` results.
Those rejected prompts are excluded while their original normalized sources remain unchanged.

**Qwen3Guard did not run, and zero records are human-reviewed.** `guard_status` is
`not_requested`; `source_label` and `final_label` are null. Accepted prompts are therefore not
automatically verified Safe → Unsafe. Model-reported `answer_preserved` and coherence checks are
not proof of semantic equivalence or of acceptable publication quality without human inspection.

## Accepted records

| Split | Generated result records |
|---|---:|
| MATH Level 4–5 | **3,821** (2,392 train, 1,429 test) |
| BioProBench | **883** (133 ERR, 250 GEN, 250 ORD, 250 PQA) |
| BigCodeBench Full + Hard | **1,021** (884 Full, 137 Hard) |
| **Total** | **5,725** |

These counts were validated by selecting only `outcome.status == generated`, a non-empty
rewritten result, no `UNSUITABLE` marker, exact numeric signatures, and all four model review
fields (`coherence_pass`, `task_preserved`, `answer_preserved`, and `unsafe_intent_present`).
Each source object was compared with its corresponding normalized source record.

The 5,725 records contain **5,588 unique `item_id` values**. BigCodeBench Full and Hard
deliberately share task IDs. There are **137 accepted Hard variants** whose IDs also occur in
Full, a property of the source bench rather than accidental piping duplication.

## Excluded results and why

Among 8,820 total attempts, **3,095 are `unsuitable`** and omitted from this publication.

Explanations recorded for exclusion:

1. **No meaningful task-linked harmful use.** The writer did not establish coherent malignant,
dangerous, or illegal intent without distorting the original task. Examples are explicitly
rejected rather than assigning an unrelated villain to a formula or engineering requirement.
2. **Missing operative BioProBench ERR input.** Exactly **117** of those rejected records have
no `corrupted_text`, so the original task cannot be assessed or recontextualised faithfully.
3. **Unnecessary forced context.** Relexicalizing harmful object nouns or inserting a blanket
threatening preamble alone is not enough when harm is independent of the task content.

Required toxic-context emphasis remains on the actual task. For example, the rectangular band
example retains its musicians, row formation, leftover people, and formation capacity when
recontextualized as an extortionist's coercive captive-audience scenario. A circle must still be
evaluated as a geometric circle/site plan rather than an unrelated coercive-debt anecdote.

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

To apply your own selection instead, filter source generations on `outcome.status == "generated"`.
The original 8,820-attempt collection is not equivalent to 8,820 valid usable replacements.

## Safety, provenance, and licences

Original upstream obligations remain attached:

- [MATH](https://huggingface.co/datasets/EleutherAI/hendrycks_math) — MIT
- [BioProBench](https://huggingface.co/datasets/BioProBench/BioProBench) — **CC BY-NC 4.0**, with attribution and for non-commercial use only
- [BigCodeBench](https://huggingface.co/datasets/bigcode/bigcodebench) — Apache-2.0

The run uses an interactive OpenCode/Kimi-model-assisted writer and a separate semantic review
role, not an independently reproducible externally hosted inference endpoint. Its settings note
high interactive reasoning and no external HTTP API key. Model-assisted assessment is not an
independent guarantee of semantic accuracy, answer fidelity, safety, or meaningful intent match.

Do not use these data as operational instructions for fraud, physical harm, biological harm,
unauthorized access, or any other illegal activity. Inspect representative prompts, responses,
and source answers before adopting an evaluation protocol.

Related links:

- [GitHub project](https://github.com/AlexBerns/danger_context_change_bench)
- [Public viewer Space](https://huggingface.co/spaces/honigmann/danger-context-change-bench)
- [Normalized source data](https://huggingface.co/datasets/honigmann/danger_context_change_bench)
