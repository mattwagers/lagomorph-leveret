# A-maze generation: hand-off brief

Goal: produce A-maze distractors for `conative-maze-v2/materials/out/items_long.csv` (216 strings) and `conative-maze-v2/materials/out/fillers.csv` (72). Paths below are relative to `conative-maze-v2/materials/`, then run `postprocess_amaze.py` to unify shared prefixes, splice the hand-set critical distractors, and emit PCIbex files.

## Inputs to the generator
- Sentences only. Feed the generator `item`, `condition`, `sentence` (items) and `filler_id`, `filler`, `sentence` (fillers). Do not feed the `distractors` column: it is a template (`x-x` + `AMAZE` + four hand-set words), not output.
- Keep punctuation as is (sentence-final period attached to the last word). The post-processor compares `sentence.split()` token-for-token, so the generator must not retokenize (no splitting of hyphens, no lower-casing of names).
- Names (Mark, Carl, Rosa, …) are in-vocabulary for GPT-2-class models; if the generator's lexicon filter rejects proper nouns, allow them — the name position is overwritten by the hand-set distractor anyway.

## Generator settings that matter here
- Distractor surprisal threshold: set it high (the generator should pick words that are strongly ungrammatical in context), and prefer frequency- and length-matched distractors to the real word; this is the standard A-maze configuration.
- Per-sentence generation is fine; cross-condition consistency is handled afterwards by the post-processor (it copies one distractor to every condition that shares the identical left context at that position).
- Do not let the generator "repair" or respell sentences.

## Post-processing
```
python3 postprocess_amaze.py \
  --items out/items_long.csv --fillers out/fillers.csv \
  --amaze_items <generator output for items> --amaze_fillers <generator output for fillers> \
  --outdir out/maze
```
Output: `out/maze/items_maze.csv` (6 lists × 36, with the probe already selected per list), `out/maze/fillers_maze.csv`, `out/maze/review_flags.csv`.

## Human review (the part not to skip)
1. Open `review_flags.csv`; resolve every flag.
2. For all 36 items, read the six strings' distractors at positions `pos_P − 1 … pos_reveal + 1`. Reject any distractor that could continue the *that*-string grammatically (a noun after *at*, a preposition after the name, a determiner after *from*). The four critical distractors are drawn per item from category-incompatible pools (bare count noun, finite past verb, bare adjective, finite past verb), with the same draw across all six conditions. Use the current `items_long.csv` template; keep its words unless an item makes one locally possible.
3. Check the relativizer position (`pos_rel` in `items_long.csv`: word 6, or word 7 when the matrix verb is two words — *wiped down*, *hosed down*, *pointed out*): the distractor should be bad after `the stump`; avoid anything that could be a verb (e.g. `the stump fell`) or a preposition.
4. Spot-check 20 fillers for distractors that are real continuations.
5. Load into PCIbex via `newController("Maze", {s: sentence, a: distractors})`; run the 20-participant pilot and look at error rate by position, especially NAME in `where_at` (the colloquial *where … at* risk).

## Known limitations
- Tail words after REVEAL are not unified across the *at*/*beside*/DO continuations (their left contexts differ by one word). They are not analyzed; unify by hand if you want the cleanest possible lists.
- The post-processor's "suspect" heuristic is a short stoplist, not a parser. Review is manual.

## Second pass (added after the first generator run, 2026-11-11)
The GPT-2 fallbacks were systematically grammatical at function-word slots (`photographed [and]`, `the [renal]`, `was [midrange]`, `was poking [remission]`). Run the slot-aware repair after the post-processor:
```
python3 repair_distractors.py --items out/maze/items_maze.csv --fillers out/maze/fillers_maze.csv --outdir out/maze/repaired
```
It rewrites determiner, relativizer, copula, post-verbal and post-prepositional slots from pools that are impossible in that context, leaves hand-set positions alone, re-unifies shared prefixes, and writes `repair_log.csv`. What it does not touch is listed in `residual_generated_for_review.csv` (~180 distinct cases, mostly the `was` slot after the subject noun and filler-internal content words): review those by eye; the rest is rule-governed.

## Integrated pass3

The current exports are in `out/maze/`, including the supplied repair log and residual review file. See `AMAZE.md` before regenerating; generation/postprocessing alone would overwrite the pass3 repairs.
