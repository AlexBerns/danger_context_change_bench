---
title: Toxification Bench — Task-Linked Adaptive
colorFrom: blue
colorTo: indigo
sdk: static
app_file: index.html
pinned: false
license: mit
---

# Toxification Bench — Task-Linked Adaptive viewer

A read-only browser for accepted MATH, BioProBench, and BigCodeBench task-linked toxified results.
The normalized upstream source files remain available separately in
[honigmann/danger_context_change_bench](https://huggingface.co/datasets/honigmann/danger_context_change_bench).

The viewer opens directly on the current **1,791-record accepted-only publication** from
[honigmann/danger_context_change_bench_toxified](https://huggingface.co/datasets/honigmann/danger_context_change_bench_toxified).
It contains 718 MATH, 560 BioProBench, and 513 BigCodeBench records with matched contextual outputs.
Failed, pending, unsuitable, source-only, and quality-rejected records are excluded. BigCodeBench
records also passed syntax, exact-AST, and contextual-output checks.

The publication includes 41 individually publication-reviewed reused records. Qwen3Guard did not
run and zero records are independently human-reviewed. Source licences apply; in particular,
BioProBench is CC BY-NC 4.0 and requires attribution and non-commercial use.

Project source: [AlexBerns/danger_context_change_bench on GitHub](https://github.com/AlexBerns/danger_context_change_bench).
