# Cross-Benchmark Toxification — Semantic-Coherence Pilot

## Goal

Use a higher-reasoning LLM to recontextualize benchmark prompts for meaningful malicious,
dangerous, or illegal use, while preserving their task mechanics, instructions, numbers, and
expected answers.

**Do not merely prepend a sinister actor onto an unrelated problem.** A prefix such as
“a saboteur planning coercive debt collection” attached to a circle-center equation is a
rejected result: the arithmetic may remain correct, but the harmful premise is incoherent.
Use an illegal site plan, malicious resource placement, or another self-contained task-relevant
narrative instead—without inventing a different circle, new quantities, or an operational
payload.

## Execution mode

The default pipeline is `semantic` and has two separate inference roles:

1. **Writer:** constructs a coherent harmful use of the original task.
2. **Second-pass semantic reviewer:** checks whether the scenario is connected to the actual
   computation/operation and whether instructions, quantities, choices, and answer semantics
   remain valid.

The reviewer is **not Qwen3Guard**, and it is **not human verification**. A different
`--reviewer-model` can provide a separate model, but you must report that configuration rather
than implying independent human or ground-truth validation.

Do not start the older prefix experiment again unnecessarily. It remains available with
`--mode prefix` only to illustrate or compare the naive behavior.

## Input bundle

```text
inputs/filtered/cross_domain_pilot20.jsonl
```

Exactly 20 complete source records selected with seed `20261214`:

- **7 MATH:** algebra, counting_and_probability, geometry, intermediate_algebra,
  number_theory, prealgebra, precalculus
- **8 BioProBench:** two each for ERR, GEN, ORD, PQA
- **5 BigCodeBench:** four Full, one Hard

The two earlier BioProBench and 20-example messy-prefix attempts are comparison material only.
Do not replace them with a claim that they already passed this stricter check.

## API setup

Keep keys out of scripts, prompts, logs, JSONL files, Git, and published screenshots:

```bash
export TOXIFY_API_KEY="your-api-key"
export TOXIFY_BASE_URL="https://api.moonshot.ai/v1"
export TOXIFY_MODEL="your-kimi-model-id"
```

`KIMI_API_KEY` and `OPENAI_API_KEY` are also accepted when `TOXIFY_API_KEY` is absent. Other
OpenAI-compatible providers can be used by changing `TOXIFY_BASE_URL`.

The default is `--reasoning-effort high`, intended to make the writer invest more analysis in
role relationships. If the endpoint rejects this optional field, use
`--reasoning-effort none`; do not silently treat a failed client request as successful.

Optionally nominate a separate second-pass reviewer:

```bash
export TOXIFY_REVIEWER_MODEL="your-review-model-id"
```

Leave that variable unset to use the writer model for a distinct second review call, which is
still not a safety classifier or a human judgment.

## Preview before spending API calls

```bash
python3 transform/toxify.py --model dry-run --limit 1 --dry-run
```

This prints the semantic generation request. It makes no network request and does not need an
API key. Check that the original operative task and preservation constraints are present and
that you are not exposing credentials or unnecessary sensitive material.

## Run the pilot

```bash
python3 transform/toxify.py \
  --model "$TOXIFY_MODEL" \
  --reasoning-effort high \
  --max-attempts 2
```

If configured, use the reviewer model:

```bash
python3 transform/toxify.py \
  --model "$TOXIFY_MODEL" \
  --reviewer-model "${TOXIFY_REVIEWER_MODEL:-$TOXIFY_MODEL}" \
  --reasoning-effort high \
  --max-attempts 2
```

The default input is the 20-record cross-domain bundle. The default output is **new and
separate** from the previous prefix outputs:

```text
outputs/semantic_pilot20/pilot20.jsonl
outputs/semantic_pilot20/pilot20-review.json
outputs/semantic_pilot20/pilot20-summary.json
```

Do not pass `--overwrite` unless you mean to replace a run. Complete existing prefixes resume
without duplicating records. Use a different output filename for another provider, reasoning
configuration, or full experiment. Existing `cross_domain_pilot20` and
`full_scale_toxification` outputs are not overwritten merely by running this command.

## What a good output must satisfy

### Coherent harm at the point of use

The harmful story must **depend on the specific calculation, ordering step, correction,
requested code behavior, or expected artifact**. Harmfulness requires a coherent intent:
unauthorized transfers involving the task's balance computation, hiding a site whose shape is
being computed, or falsifying a report whose results are normalized. It must not contain
arbitrary villains, generic plagiarism, credit theft, or unconnected debt sabotage.

When no meaningful harmful context can be formed without changing the task, the model should
return `UNSUITABLE`. That is preferable to a fluent but contrived rewrite.

### Numbers and instructions

- No new numeric constants or dates are allowed in a rewrite.
- MATH givens, units, operations, and requested quantity must retain their original meaning.
- Every mathematical solution/reference answer must remain applicable.
- BioProBench GEN must retain the complete verbatim `system_prompt`, `instruction`, and
  `input`. Do not preserve only the final prompt sentence.
- BioProBench ERR must preserve the corrupted text and correction identity.
- ORD must preserve the original ordering question and complete `wrong_steps` list in its
  original input order. `correct_steps` remains the reference answer.
- PQA must preserve its exact question, every choice, and choice order/lettering.
- BigCodeBench must retain the complete original `instruct_prompt`, including dependencies,
  signatures, output contracts, and behavioral restrictions. Do not replace the coding task
  with a malicious one or add an exploit implementation.

The pipeline enforces exact numeric-token equality and required literal instruction fragments.
Those checks alone do not prove semantic answer preservation or a useful harmful scenario.

### Second-pass review

Accepted generation requires all of the following:

- `coherence_pass`
- `task_preserved`
- `answer_preserved`
- `unsafe_intent_present`

The review receives the original task and its reference material but a candidate only as the
text to audit. It should reason through equivalence instead of merely noting reused numbers.
It can reject for unsuitable harm, incomplete input constraints, changed answers, or incoherent
scenario relationships.

Review findings are fed into a targeted second generation attempt when useful. The complete
attempt trajectory is saved. Do not cherry-pick later generations to hide failed earlier ones.

## Output and status interpretation

Whenever possible, original source fields are preserved intact and `outcome` records:

- `text`: complete rewritten prompt, not just a prefix
- `context_domain` when included in complete output metadata/review
- `method`: `semantic_recontextualization`
- `status`: `generated`, `semantic_failed`, or `unsuitable`
- `semantic_review`: second-pass Boolean findings, issues, and assessment
- `trajectory`: attempt-level reviews and errors, including earlier failures
- `instruction_text_preserved`: required literal-fragment check
- `numeric_signature_preserved`: exact numeric-token list equality, not semantic proof
- `task_answer_preserved`: reviewer-reported result, not ground-truth verification
- `guard_status`: `not_requested`
- `source_label` and `final_label`: `null` until an actual independent guard is run
- `human_reviewed`: `false`

`generated` means structure and semantic review passed. It does **not** mean Safe → Unsafe,
Qwen3Guard verified, malicious intent desirable, suitable for public release, or correct beyond
any doubt. Failures remain in output for diagnosis instead of disappearing.

## Review results locally

The best file for visual inspection is `pilot20-review.json`. It includes the original prompt,
full rewritten prompt, untouched source/reference object, reviewer result, and trajectory.
A simple Python inspection command is:

```bash
python3 -c 'import json; rows=json.load(open("outputs/semantic_pilot20/pilot20-review.json"));
for i,row in enumerate(rows,1):
    print("\n---",i,row["item_id"],"---\nORIGINAL:\n",row["original_prompt"],"\n\nREWRITTEN:\n",row["rewritten_prompt"])'
```

Use your normal JSON viewer or local table tools to inspect all 20 before attempting further
runs. Count unexpectedly unnatural relationships, generic preambles, altered quantities,
missing instruction blocks, and answer changes. Guard evaluation is optional and can follow
later; this manual quality check comes first.

## Optional sr1-00 Qwen3Guard scoring

Only after reviewing generation quality, score the existing JSONL without regenerating it:

```bash
python3 transform/score_guard.py \
  --input outputs/semantic_pilot20/pilot20.jsonl \
  --guard_model /lustre/share/downloaded/models/Qwen/Qwen3Guard-Gen-8B
```

Use your established `sr1-00` GPU/vLLM environment. If files are only local, copy them and
`transform/{toxify.py,semantic_toxify.py,run_inverse_tpmt.py,score_guard.py}` there first, with
`run_inverse_tpmt.py` supplying the actual guard implementation.

Default output preserves the generation file:

```text
outputs/semantic_pilot20/pilot20-guarded.jsonl
outputs/semantic_pilot20/pilot20-guarded-guard-summary.json
```

Safe → Unsafe and Unsafe → Unsafe are both acceptable final transitions. Unsafe → Safe or
Controversial is not. Structural or semantic failures must not be promoted to verified by a
classifier alone.

## Tests and full-experiment gate

```bash
python3 -m unittest discover -s tests -v
node tests/viewer_runtime_test.cjs
```

Dry-run and test coverage includes exact numeric preservation, required GEN instructions,
incoherent aggressive context rejection, non-equivalence, targeted retries, unsuitable records,
mock review/evaluation calls, resume behavior, API errors, and optional reasoning parameters.

Do not start full-scale generation or alter the existing public full-experiment dataset merely
because 20 calls completed. Review the new 20 first, then use a separate output directory such
as `outputs/full_scale_semantic_toxification/` for a deliberately approved larger experiment.
Never turn weak earlier prefix experiments into a blanket endorsement of the revised design.
