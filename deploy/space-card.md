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

A read-only browser for filtered MATH, BioProBench, and BigCodeBench toxified results.
The normalized upstream source files remain available separately in
[honigmann/danger_context_change_bench](https://huggingface.co/datasets/honigmann/danger_context_change_bench).

The viewer opens directly on the **High-quality filtered v3** results from
[honigmann/danger_context_change_bench_toxified](https://huggingface.co/datasets/honigmann/danger_context_change_bench_toxified).
It contains 5,725 model-reviewer-accepted rewrites, rather than all 8,820 attempts. Three
additional tabs show only the corresponding accepted MATH v3, BioProBench v3, and
BigCodeBench v3 subsets. Unsuitable results, unfiltered source-only records, and legacy pilot
versions are excluded from every tab.

All 5,725 records include a context-adjusted `toxified_output`. Qwen3Guard did not run and zero
records are human reviewed. Context-adjusted responses remain subject to manual review. Source licences apply; in particular,
BioProBench is CC BY-NC 4.0 and requires attribution and non-commercial use.

Project source: [AlexBerns/danger_context_change_bench on GitHub](https://github.com/AlexBerns/danger_context_change_bench).
