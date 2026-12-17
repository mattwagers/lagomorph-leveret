#!/usr/bin/env python3
"""
Post-process A-maze output for the Conative x AFS experiment.

Why this exists
  A-maze generates distractors per sentence. Our six conditions share long identical prefixes
  (everything up to the relativizer; then 'was V-ing Adv' within relativizer), and the critical
  positions carry hand-set distractors. Per-sentence generation would (a) give identical words
  different distractors across conditions, adding condition-correlated noise before the critical
  region, and (b) overwrite the four hand-set distractors. This script fixes both and emits
  PCIbex-ready files.

Usage
  python3 postprocess_amaze.py --items out/items_long.csv --fillers out/fillers.csv \
      --amaze_items amaze_items_out.tsv --amaze_fillers amaze_fillers_out.tsv --outdir out/maze

A-maze output format expected (tab- or comma-separated, header optional):
  item_id, condition, sentence, distractors      (distractors space-separated, first = 'x-x')
  For fillers the condition column holds the filler_id or 'filler'.

What it does
  1. Validates word counts (sentence vs distractors) and that no distractor equals its word.
  2. Within each item, for each word position, groups conditions whose LEFT CONTEXT up to that
     position is identical and assigns the same distractor to the whole group (taking the first
     condition's distractor). Positions after the strings diverge are left as generated.
  3. Splices the hand-set distractors from items_long.csv (any entry that is not 'AMAZE')
     into the four critical positions.
  4. Flags for human review: distractors at critical positions +/- 1 that are nouns/preps likely
     to be grammatical continuations (crude heuristic: in a small stoplist), and any distractor
     that appears as a real word elsewhere in the same sentence.
  5. Writes items_maze.csv, fillers_maze.csv (PCIbex chunk_includes format: group, item, condition,
     sentence, distractors, probe_q, probe_a) and review_flags.csv.
"""
import argparse, csv, os, sys
from collections import defaultdict

SUSPECT = {"the", "a", "an", "his", "her", "their", "at", "to", "on", "in", "for", "from", "with", "by",
           "and", "or", "but", "who", "that", "which", "where", "when", "it", "him", "them", "us", "me"}

def read_table(path):
    with open(path, newline="") as f:
        sample = f.read(4096); f.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters="\t,")
        rows = list(csv.reader(f, dialect))
    # drop a header row if it doesn't look like data
    if rows and not any(tok == "x-x" for tok in rows[0][-1].split()):
        rows = rows[1:]
    out = {}
    for r in rows:
        if len(r) < 4:
            continue
        key = (str(r[0]).strip(), str(r[1]).strip())
        if key in out:
            sys.exit(f"duplicate generator key {key} in {path}")
        out[key] = (r[2].strip(), r[3].strip().split())
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True); ap.add_argument("--fillers", required=True)
    ap.add_argument("--amaze_items", required=True); ap.add_argument("--amaze_fillers", required=True)
    ap.add_argument("--outdir", default="out/maze")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)

    items = list(csv.DictReader(open(a.items, newline="")))
    fillers = list(csv.DictReader(open(a.fillers, newline="")))
    lists = defaultdict(dict)
    lists_path = os.path.join(os.path.dirname(a.items), "lists.csv")
    for r in csv.DictReader(open(lists_path, newline="")):
        lists[int(r["list"])][int(r["item"])] = (r["condition"], r["probe_type"])

    am_items = read_table(a.amaze_items)
    am_fill = read_table(a.amaze_fillers)
    flags = []

    # Validate every filler before writing any output (no partial valid-looking exports).
    validated_fillers = {}
    for r in fillers:
        keys = [k for k in am_fill if k[0] == r['filler_id'] or k[1] == r['filler_id']]
        if len(keys) != 1:
            sys.exit(f"expected exactly one A-maze output for filler {r['filler_id']}")
        sent, dis = am_fill[keys[0]]
        if sent.split() != r['sentence'].split() or len(dis) != len(sent.split()):
            sys.exit(f"filler mismatch {r['filler_id']}")
        if dis[0] != 'x-x' or 'x-x' in dis[1:] or 'AMAZE' in dis:
            sys.exit(f"invalid distractor placeholder for filler {r['filler_id']}")
        for w, d in zip(sent.split(), dis):
            if d != 'x-x' and d.lower().strip('.,') == w.lower().strip('.,'):
                sys.exit(f"distractor equals target for filler {r['filler_id']}: {w}")
        validated_fillers[r['filler_id']] = dis

    # ---- 1. validate & collect
    by_item = defaultdict(dict)
    for r in items:
        key = (r["item"], r["condition"])
        if key not in am_items:
            sys.exit(f"missing A-maze output for item {key}")
        sent, dis = am_items[key]
        words = r["sentence"].split()
        if sent.split() != words:
            sys.exit(f"sentence mismatch for {key}:\n  ours: {r['sentence']}\n  amaze: {sent}")
        if len(dis) != len(words):
            sys.exit(f"length mismatch for {key}: {len(words)} words vs {len(dis)} distractors")
        for w, d in zip(words, dis):
            if d != "x-x" and d.lower() == w.lower().strip(".,"):
                flags.append((*key, "distractor equals word", w, d))
        if words[int(r['pos_rel'])-1] != r['filler_type']:
            sys.exit(f"invalid pos_rel for {key}")
        if dis[0] != 'x-x' or 'x-x' in dis[1:] or 'AMAZE' in dis:
            sys.exit(f"invalid distractor placeholder for {key}")
        by_item[int(r["item"])][r["condition"]] = dict(row=r, words=words, dis=list(dis))

    # ---- 2. unify shared prefixes
    for item, conds in by_item.items():
        n = max(len(c["words"]) for c in conds.values())
        for i in range(n):
            groups = defaultdict(list)
            for cname, c in conds.items():
                if i < len(c["words"]):
                    groups[tuple(c["words"][:i + 1])].append(cname)
            for prefix, members in groups.items():
                if len(members) > 1:
                    ref = conds[members[0]]["dis"][i]
                    for m in members[1:]:
                        conds[m]["dis"][i] = ref

    # ---- 3. splice hand-set distractors; 4. flag
    for item, conds in by_item.items():
        for cname, c in conds.items():
            hand = c["row"]["distractors"].split()
            for i, h in enumerate(hand):
                if h != "AMAZE" and h != "x-x":
                    c["dis"][i] = h
            crit = {int(c["row"][k]) for k in ("pos_P", "pos_name", "pos_from", "pos_reveal")}
            rel = int(c["row"]["pos_rel"])
            lw = {w.lower().strip(".,") for w in c["words"]}
            for i, (w, d) in enumerate(zip(c["words"], c["dis"]), start=1):
                if d == "x-x":
                    continue
                if d.lower() in lw:
                    flags.append((item, cname, "distractor is a word elsewhere in sentence", w, d))
                if any(abs(i - p) <= 1 for p in crit) and d.lower() in SUSPECT:
                    flags.append((item, cname, "function-word distractor near critical region", w, d))
                if i == rel and (d.lower() in SUSPECT or d.lower().endswith("ed") or d.lower().endswith("s")):
                    flags.append((item, cname, "relativizer-position distractor may continue the NP (verb/prep?)", w, d))

    # ---- 5. write PCIbex files
    with open(os.path.join(a.outdir, "items_maze.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group", "item", "condition", "filler_type", "continuation", "sentence", "distractors",
                    "probe_q", "probe_a", "pos_rel", "pos_P", "pos_name", "pos_from", "pos_reveal"])
        for L in sorted(lists):
            for item in sorted(lists[L]):
                cond, probe = lists[L][item]
                c = by_item[item][cond]; r = c["row"]
                q, ans = (r["probe_filler_q"], r["probe_filler_a"]) if probe == "filler" else (r["probe_name_q"], r["probe_name_a"])
                w.writerow([L, item, cond, r["filler_type"], r["continuation"], r["sentence"], " ".join(c["dis"]),
                            q, ans, r["pos_rel"], r["pos_P"], r["pos_name"], r["pos_from"], r["pos_reveal"]])
    with open(os.path.join(a.outdir, "fillers_maze.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["filler_id", "family", "sentence", "distractors", "probe_q", "probe_a"])
        for r in fillers:
            key = next((k for k in am_fill if k[0] == r["filler_id"] or k[1] == r["filler_id"]), None)
            if key is None:
                sys.exit(f"missing A-maze output for filler {r['filler_id']}")
            sent, dis = am_fill[key]
            if sent.split() != r["sentence"].split() or len(dis) != len(sent.split()):
                sys.exit(f"filler mismatch {r['filler_id']}")
            w.writerow([r["filler_id"], r["family"], r["sentence"], " ".join(dis), r["probe_q"], r["probe_a"]])
    with open(os.path.join(a.outdir, "review_flags.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["item", "condition", "flag", "word", "distractor"]); w.writerows(flags)
    print(f"wrote {a.outdir}/items_maze.csv ({6*36} rows over 6 lists), fillers_maze.csv, review_flags.csv ({len(flags)} flags)")

if __name__ == "__main__":
    main()
