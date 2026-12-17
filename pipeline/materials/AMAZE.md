# A-maze generation

## Current integrated version (pass 4, 2026-12-16)

`out/maze/` now holds pass 4 (see `../README.md`). The pass-3 integration that used to be here, with its `integration_manifest.json`, review queue and residual list, is under `out/archive/pass3-integrated/`. The residual list was reviewed by hand and accepted (a few N-N compounds, none in the critical region). Pass-4 distractors were rescored with GPT-2 (`out/surprisal/`). The files that go to the Farm come from `export_ibex.py`, which also capitalizes and punctuates distractors to match the real word.

Validate or refresh review files without overwriting pass3:

```sh
python3 verify_amaze.py
python3 review_amaze.py
```

To start a **new generation** from `conative-maze-v2/materials/` (this replaces the current exports):

```sh
python3 generate_amaze.py
python3 postprocess_amaze.py --items out/items_long.csv --fillers out/fillers.csv --amaze_items out/amaze/items_generated.csv --amaze_fillers out/amaze/fillers_generated.csv --outdir out/maze
python3 repair_distractors.py --items out/maze/items_maze.csv --fillers out/maze/fillers_maze.csv --template out/items_long.csv --outdir out/repaired
```

The repair script is the merged v2_5 implementation. Its output is a new automated repair pass; it does not reproduce the supplied pass3 edits. Preserve the supplied pass3 exports until a replacement is reviewed.

Dependencies: Python, torch, transformers, wordfreq==3.1.1. The generator also looks for project-local dependencies in `.amaze-deps/`. GPT-2 must already be cached; loading is offline. The English dictionary is `/usr/share/dict/words` on macOS. To install wordfreq locally: `python3 -m pip install --target .amaze-deps wordfreq==3.1.1`.

This is a project-specific GPT-2 implementation of the A-maze selection procedure, not the upstream Boyce software. Method reference: https://vboyce.github.io/Maze/intro.html and parameter guidance: https://vboyce.github.io/Maze/advice.html .

Only identifiers and sentence text are consumed by generation. Each original sentence is emitted verbatim; internal GPT-2 BPE tokenization never changes the whitespace-delimited Maze words. Surprisal is in bits. Real-word surprisal sums all its BPE tokens, including attached punctuation. Distractors are dictionary-validated lowercase words represented by one leading-space GPT-2 token, so their scores require no approximation over multiple tokens. This restricts the candidate lexicon, particularly for long words; consult match warnings.

Selection seeks at least 18 bits of contextual surprisal and 8 bits more surprisal than the actual word. Within passing candidates it prioritizes length difference <=1 and Zipf-frequency difference <=0.6, then matching distance. If none pass, it records a fallback explicitly. The wider search permits length difference <=2 and Zipf difference <=1.25. Frequency matching for names uses their lowercased frequency entry and does not reject them. The first Maze position uses `x-x`.

`generation_audit.csv` records all generated choices before the four critical positions are replaced and slot repairs are integrated. `generation_manifest.json` records model/version, source hashes, and settings. Identical prefixes share cached choices. The postprocessor preserves the critical hand-set distractors and exports six lists. Root-level handoff and postprocessor now delegate to the canonical materials versions.

## Review status

Exports are **drafts pending human review and pilot**, not approved stimuli. The audit thresholds measure model probability, not grammaticality. `review_flags.csv` is only a heuristic; an empty file does not certify distractors. `review_queue.csv` includes every final alternative, a contextual prefix, effective generation metrics, and blank human-decision fields. Review all critical neighborhoods and relativizers, all flags and threshold/matching fallbacks, and at least 20 fillers as described in HANDOFF-amaze.md. Hand-set critical distractors intentionally take priority over frequency matching.

The validation script checks exact sentences, all four critical distractors, shared prefixes, six lists, filler coverage, and intentional final-period retokenization failures for both inputs. All inputs are validated before any export files are written. The pilot and PCIbex deployment are separate steps; there is no live experiment in this repository.
