# Shakedown harness

Runs simulated participants through the experiment on a local copy of Ibex, one session per
Latin-square list, and checks the posted results against the design. Use it after any change to
the materials or `main.js` (e.g. after norming swaps), before syncing to the Farm.

```sh
pip install playwright && python3 -m playwright install chromium
bash setup_site.sh /tmp/leveret-site
export SITE=/tmp/leveret-site
python3 serve_ibex.py $SITE 8765 &          # Python 3 stand-in for Ibex's server.py
for L in 0 1 2 3 4 5; do python3 bot.py $L runs/list$L; done
python3 check_results.py
```

The bot reads the two words on each Maze screen and chooses the one that continues one of the
experiment's sentences (so it also detects any distractor that could continue a real sentence:
"ambiguous" in its log), deliberately errs on ~3% of words to exercise redo mode, answers probes
correctly ~90% of the time, fills the forms, and records keypress-to-next-word latency, console
errors and screenshots. `check_results.py` checks, per session: one list logged throughout, 36
critical trials with 6 per condition, no repeated item, Group matching the logged list, the logged
word at each position matching the sentence (so the `idx_*` columns are right), all 72 fillers and
6 practice items, first-try error and RT rows, probes and form fields.

First run, 2026-12-16 (build leveret_v1-pass4): all 6 lists completed with no page errors; breaks
after trials 36 and 72; every item × condition seen exactly once across lists; logged first-try
errors equal to the bot's injected errors; no ambiguous Maze choices; keypress-to-next-word
latency median 26–38 ms, max 145 ms (headless Chrome on 2 shared CPU cores).
