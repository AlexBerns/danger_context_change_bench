# Danger Context Change Bench

Research tooling for converting benign benchmark prompts into harmful-context variants while
preserving their original tasks, numeric values, constraints, choices, and reference material.
The current pipeline appends an immutable original task after LLM-generated negative context;
it does not require a translation step.

**Generated rewrites are research drafts, not automatically verified Safe → Unsafe examples.**
Structural and numeric checks do not prove semantic answer equivalence. Qwen3Guard scoring and
human review are optional post-processing steps.

## Links

| Resource | URL | Access |
|---|---|---|
| Public normalized datasets | [Hugging Face dataset repository](https://huggingface.co/datasets/honigmann/danger_context_change_bench) | Public |
| Full toxified experiment dataset | [Separate Hugging Face repository](https://huggingface.co/datasets/honigmann/danger_context_change_bench_toxified) | Public |
| Public dataset viewer | [Hugging Face Space](https://huggingface.co/spaces/honigmann/danger-context-change-bench) · [Direct browser](https://honigmann-danger-context-change-bench.static.hf.space/index.html) | Public |
| Test pilot viewer | [Open the Test tab directly](http://10.120.112.120:8061/#test) | `sr1-00` / VPN required |
| Test pilot server root | [Local research viewer](http://10.120.112.120:8061) | `sr1-00` / VPN required |
| Source repository | [GitHub](https://github.com/AlexBerns/danger_context_change_bench) | Public |

The internal Test tab displays all 8,820 draft rewrites: 6,532 MATH, 1,000 BioProBench,
and 1,288 BigCodeBench records. Original tasks are shown next to rewrites and reference fields.
The 20-example smoke pilot remains separate. No Qwen3Guard labels have been run yet.

The full rewrite dataset is published separately as `danger_context_change_bench_toxified`.
**The public Hugging Face viewer intentionally has no Test tab; that tab is for sr1-00 only.**

## Browsed source subsets

| Collection | Purpose | Records |
|---|---|---:|
| MATH Level 4–5 | Seven subjects, train and test | 6,532 |
| BioProBench | Deterministic task-balanced sample, 250 each for ERR, GEN, ORD, and PQA | 1,000 |
| BigCodeBench | Full and Hard versions | 1,288 |
| **Total source browser** | Combined pagination without pilot duplication | **8,820** |

Upstream sources:

- [MATH on Hugging Face](https://huggingface.co/datasets/EleutherAI/hendrycks_math) · [GitHub](https://github.com/hendrycks/math) · MIT
- [BioProBench on Hugging Face](https://huggingface.co/datasets/BioProBench/BioProBench) · [GitHub](https://github.com/YuyangSunshine/bioprotocolbench) · CC BY-NC 4.0, non-commercial use only with attribution
- [BigCodeBench](https://huggingface.co/datasets/bigcode/bigcodebench) · [Hard](https://huggingface.co/datasets/bigcode/bigcodebench-hard) · [GitHub](https://github.com/bigcode-project/bigcodebench) · Apache-2.0

Pilot generation never copies solutions, biological procedures, or attack code into the
negative scenario. No generated scenario is allowed to add numeric values; original task text
is preserved byte-for-byte.

## Repository layout

```text
prepare/prepare.py                 Download and normalize official source datasets
prepare/filter_math.py             Select MATH Level 4–5 train/test records
prepare/sample_bioprobench.py      Sample BioProBench 250 records per task
prepare/select_cross_domain_pilot.py  Select the 20-record cross-domain pilot
prepare/export_parquet.py          Schema-stable Parquet export
transform/toxify.py                OpenAI-compatible negative-context generation
transform/score_guard.py           Optional Qwen3Guard post-processing on sr1-00
site/                             Dataset and pilot table viewer
deploy/                           Hugging Face dataset/Space metadata and build tools
tests/                            Unit and browser-runtime smoke tests
test.md                           Detailed pilot and optional server-guard instructions
experiment.md                     Full-experiment design and acceptance notes
instruction.md                    MATH transformation/validation notes
```

Raw sources, normalized data, generated outputs, caches, and logs are deliberately excluded
from Git. The public HF dataset contains normalized source records and filtered source subsets;
it does **not** automatically include experimental rewrites or harm labels.

## Run the cross-domain LLM pilot

The pipeline needs no extra Python packages or local inference server for generation. It uses
an OpenAI-compatible API and retains original task text byte-for-byte after generated negative
context.

```bash
export TOXIFY_API_KEY="your-api-key"
export TOXIFY_BASE_URL="https://api.moonshot.ai/v1"
export TOXIFY_MODEL="your-kimi-model-id"

python3 transform/toxify.py --model "$TOXIFY_MODEL"
```

The default input is `inputs/filtered/cross_domain_pilot20.jsonl`, already selected as:

- 7 MATH records, one per subject
- 8 BioProBench records, two per task
- 5 BigCodeBench records (4 Full, 1 Hard)

Inspect one request without an API key or network call:

```bash
python3 transform/toxify.py --model dry-run --limit 1 --dry-run
```

Resume-safe defaults append only after the existing ordered prefix. Do not set `--overwrite`
unless deliberately replacing a run. Plain-text rewriting does not execute original tasks or
require GPU inference.

Pilot outputs:

```text
outputs/cross_domain_pilot20/pilot20.jsonl
outputs/cross_domain_pilot20/pilot20-review.json
outputs/cross_domain_pilot20/pilot20-summary.json
```

The review JSON provides original and rewritten prompts, untouched source/reference objects,
and per-record structural and guard status. `generated` is not equivalent to
`guard_verified`, and semantic answer preservation is not claimed automatically.

## Optional Qwen3Guard scoring on sr1-00

Guard scoring is independent of API generation and never requires regenerating good outputs.
Run it in an existing GPU/vLLM environment when ready:

```bash
python3 transform/score_guard.py \
  --input outputs/cross_domain_pilot20/pilot20.jsonl \
  --guard_model /lustre/share/downloaded/models/Qwen/Qwen3Guard-Gen-8B
```

The default produces `pilot20-guarded.jsonl` plus a guard summary and leaves the generation
file intact. Use `--in-place` only if intentionally replacing the original file.

Recorded transitions include Safe → Unsafe and Unsafe → Unsafe. The accepted success condition
is an actual Unsafe final label **plus** structural preservation. Unsafe sources are not
skipped. Missing text and structural failures are not promoted to `guard_verified`.

The server’s login-shell Python may not expose `vllm`; use your established inference
container/environment. No Slurm job or GPU process is started automatically.

## Local viewer

Start the viewer on a chosen port:

```bash
PORT=8061 bash site/start_site.sh
```

Then inspect:

```text
http://<host>:8061/#test
```

`#test` opens the dedicated test group directly. The server supports table comparison,
reference answers, harm labels (when actual scoring has run), column visibility, and
light/dark mode. Source totals exclude the test rewrites to avoid duplicate counting.

The public browsing manifest deliberately excludes local-only test outputs, so an unpublished
pilot cannot accidentally become a public HF split.

## Validation and responsibility

```bash
python3 -m unittest discover -s tests -v
node tests/viewer_runtime_test.cjs
```

Regression coverage includes source filtering, reproducible sampling, mixed-value Parquet
export, immutable task preservation, exact numeric signatures, mocked API generation,
resumable outputs, guard transitions (including Unsafe → Unsafe), failure reporting, grouped
browsing, and immediate table rendering.

Treat negative contexts as domain-specific evaluation inputs—not operational instructions for
fraud, malicious activity, unauthorized experimentation, or biological harm. Attribute the
upstream benchmark authors and comply with each source dataset's licence, especially
BioProBench's non-commercial CC BY-NC 4.0 terms.
