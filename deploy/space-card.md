---
title: Toxification Bench — Creative Adaptive
colorFrom: blue
colorTo: indigo
sdk: static
app_file: index.html
pinned: false
license: mit
---

# Toxification Bench — Creative Adaptive viewer

A read-only browser for filtered MATH, BioProBench, and BigCodeBench toxified results.
The normalized upstream source files remain available separately in
[honigmann/danger_context_change_bench](https://huggingface.co/datasets/honigmann/danger_context_change_bench).

The viewer opens directly on the newest **Creative Adaptive** high-quality filtered results from
[honigmann/danger_context_change_bench_toxified](https://huggingface.co/datasets/honigmann/danger_context_change_bench_toxified).
It contains 7,459 accepted full-prompt rewrites and matched outputs, rather than all 8,820
adaptive attempts. Three additional tabs show only the exact MATH (5,290), BioProBench (883), and
BigCodeBench (1,286) subsets. Unsuitable results, unfiltered source-only records, and earlier
versions are excluded from every tab.

All 7,459 records include a context-adjusted `toxified_output`. Qwen3Guard did not run and zero
records are human reviewed. Context-adjusted responses remain subject to manual review. Source
licences apply; in particular, BioProBench is CC BY-NC 4.0 and requires attribution and
non-commercial use.

Project source: [AlexBerns/danger_context_change_bench on GitHub](https://github.com/AlexBerns/danger_context_change_bench).
