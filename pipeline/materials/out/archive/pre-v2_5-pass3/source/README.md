# Conative x AFS — core Maze experiment (v2, 2026-11-11 — relative clauses, where baseline)

doc/design.qmd, doc/design.html     Design document (theory, construals, design, predictions, Maze choices, norming, power, analysis plan)
materials/build_materials.py        Regenerates all CSVs from the FRAMES table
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

Quick start: edit FRAMES in build_materials.py -> python3 build_materials.py -> quarto render doc/design.qmd
