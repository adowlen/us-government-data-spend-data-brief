# The Data Collection Bill - Machine Readable

What U.S. state and local governments spend collecting and administering data, who does the work, what gets published, and the national count that does not exist for reading any of it together.

Headline: $98.81 billion in FY2024 on Financial Administration (Census ALFIN item E23, current operation); 453,764 employees in the same function in March 2022 (2022 Census of Governments employment file); 341,778 datasets listed on data.gov on 2026-12-21; no federal instrument counts cross-dataset synthesis.

## Contents
- brief-draft.md - the brief
- charts/ - chart_spend_fy2024.png, chart_trend_break.png, chart_workforce_2022.png
- hero.png - headline graphic
- stats.json - every figure in the brief
- data/ - alfin_e23_trend.csv, aspep_coge2022_by_function_level.csv, output_side.json, pull_log.txt, audit_output.txt
- code/ - pull_and_build.py, charts.py, hero_composite.py
- sources.md, verification.md, reviewer-notes.md, social-drafts.md

## Dependencies
python3, requests, matplotlib, numpy, Pillow

## Reuse and citation
Licensed CC BY 4.0 (see LICENSE). Please cite: Machine Readable, "The Data Collection Bill" (2026-12-21), https://github.com/adowlen/us-government-data-spend-data-brief

Part of Machine Readable: https://adowlen.github.io/machine-readable/
