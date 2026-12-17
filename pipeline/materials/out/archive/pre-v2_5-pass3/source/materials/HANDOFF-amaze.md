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
2. For all 36 items, read the six strings' distractors at positions `pos_P − 1 … pos_reveal + 1`. Reject any distractor that could continue the *that*-string grammatically (a noun after *at*, a preposition after the name, a determiner after *from*). The four hand-set words (`chair`, `slept`, `cautious`, `went`) are deliberately category-incompatible; keep them unless an item makes one of them locally possible.
3. Check the relativizer position (`pos_rel` in `items_long.csv`: word 6, or word 7 when the matrix verb is two words — *wiped down*, *hosed down*, *pointed out*): the distractor should be bad after `the stump`; avoid anything that could be a verb (e.g. `the stump fell`) or a preposition.
4. Spot-check 20 fillers for distractors that are real continuations.
5. Load into PCIbex via `newController("Maze", {s: sentence, a: distractors})`; run the 20-participant pilot and look at error rate by position, especially NAME in `where_at` (the colloquial *where … at* risk).

## Known limitations
- Tail words after REVEAL are not unified across the *at*/*beside*/DO continuations (their left contexts differ by one word). They are not analyzed; unify by hand if you want the cleanest possible lists.
- The post-processor's "suspect" heuristic is a short stoplist, not a parser. Review is manual.
