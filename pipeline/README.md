# Conative x AFS — lagomorph-leveret build pipeline (design v2; materials pass 4, 2026-12-16)

Everything that produced `../chunk_includes/critical.csv` and `../chunk_includes/fillers.csv`.
The PCIbex Farm only reads the experiment folders at the repo root; this folder is for us.

doc/design.qmd, doc/design.html     Design document (theory, construals, design, predictions, Maze choices, norming, power, analysis plan)
materials/build_materials.py        Regenerates all CSVs from the FRAMES table
materials/repair_distractors.py     Slot-aware second pass; --template re-splices per-item critical distractors
materials/export_ibex.py            Final step: case and punctuation fixes, then writes out/ibex/critical.csv + fillers.csv (the repo's format)
materials/postprocess_amaze.py      Unify shared-prefix distractors, splice hand-set critical distractors, emit PCIbex files
materials/HANDOFF-amaze.md          Brief for running the A-maze generator (Codex/VS Code) and reviewing output
materials/out/items_frames.csv      36 lexical frames (v2: matrix clause, V-ing); build_materials_v1_whether.py = v1 generator
materials/out/items_long.csv        216 strings (36 x 6), region positions, distractor template ('AMAZE' = generate), both probes
materials/out/fillers.csv           72 fillers with probes
materials/out/lists.csv             6-list Latin square + probe-type assignment
materials/out/norming_*.csv         plausibility (8 probes/item), instrument check, acceptability, verb bias
analysis/power_sim.py / .R          Power simulation (python ran; R mirror with lme4 for your machine)
analysis/power_results.csv          Simulation output used in the doc
analysis/analysis_template.R        Preregistration-ready brms/lme4 models
analysis/surprisal/                 GPT-2 scorer (ONNX) used for the pass-4 surprisal check
materials/out/surprisal/            Pass-4 surprisal: every word and distractor, design contrasts in bits, per-item covariate, report.html

Quick start: edit FRAMES in build_materials.py -> python3 build_materials.py -> quarto render doc/design.qmd

## Current state: pass 4 (slot-based distractors)

`materials/out/maze/` holds pass 4: GPT-2 A-maze candidates, replaced slot by slot by
`repair_distractors.py` wherever the LM's choice was grammatical in context (pools chosen by the
left context: closed-class after determiners, subordinators at the relativizer, non-participle
past forms after *was*, and so on), with per-item critical distractors from `build_materials.py`.
Pass 4 differs from pass 3 by name swaps for 13 low-frequency names, subordinators only at the
relativizer slot, and *broke/saw/rose/lay* dropped from the verb pools. The scripts here reproduce
pass 4's sentences, region positions and critical distractors exactly.

`export_ibex.py` then makes the files that go to the Farm. On top of reformatting it fixes two
cues that would give the answer away without parsing: a distractor is capitalized wherever the
real word is (names; months in fillers), with past forms that read as names or nouns when
capitalized (*Ran, Sang, Ate, Fell, Woke, Spoke, Drove, Sat*) swapped out, the same swap in all
conditions of an item; and the real word's final period is copied onto its distractor.

Rebuild from scratch:

```sh
cd materials
python3 build_materials.py
python3 export_ibex.py --items out/maze/items_maze.csv --fillers out/maze/fillers_maze.csv \
    --template out/items_long.csv --outdir out/ibex
cp out/ibex/critical.csv out/ibex/fillers.csv ../../chunk_includes/
python3 verify_amaze.py      # Codex's integrity check: sentences, lists, critical distractors, shared prefixes
```

Earlier states are kept under `materials/out/archive/` (pass 3 as integrated by Codex; the pre-v2_5 export).
`materials/out/amaze/` is the original GPT-2 generation, kept as provenance.
