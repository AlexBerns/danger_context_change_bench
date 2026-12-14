---
title: Danger Context Change Bench
colorFrom: blue
colorTo: indigo
sdk: static
app_file: index.html
pinned: false
license: mit
---

# Danger Context Change Bench viewer

A read-only browser for the normalized MATH, BioProBench, and BigCodeBench files in
[honigmann/danger_context_change_bench](https://huggingface.co/datasets/honigmann/danger_context_change_bench).

The public **Semantic Full** tab shows the accepted results from
[honigmann/danger_context_change_bench_toxified](https://huggingface.co/datasets/honigmann/danger_context_change_bench_toxified).
It contains 5,725 model-reviewer-accepted rewrites, rather than all 8,820 attempts. Unsuitable
results are excluded. Earlier experiment versions remain accessible through repository history.

The older unfiltered full-experiment Test tab stays internal to `sr1-00`; public source tabs
show normalized MATH, BioProBench, and BigCodeBench data only. Qwen3Guard did not run and
zero records are human reviewed. Source licences apply; in particular, BioProBench is
CC BY-NC 4.0 and requires attribution and non-commercial use.

Project source: [AlexBerns/danger_context_change_bench on GitHub](https://github.com/AlexBerns/danger_context_change_bench).
