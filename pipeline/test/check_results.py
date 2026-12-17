#!/usr/bin/env python3
"""Check every results POST in site/results/raw.jsonl against the design."""
import json, csv, sys, os
from collections import Counter, defaultdict
CH = os.environ.get("SITE", "/tmp/leveret-site") + "/chunk_includes"
crit = {(r["item"], r["condition"]): r for r in csv.DictReader(open(f"{CH}/critical.csv"))}
group_of = {k: r["Group"] for k, r in crit.items()}
out = []
for ln in open(os.environ.get("SITE", "/tmp/leveret-site") + "/results/raw.jsonl"):
    body = json.loads(json.loads(ln)["body"])
    names = body[2]
    rows = [{names[i]: v for i, v in r} for r in body[3]]
    maze = [r for r in rows if r.get("PennElementName") == "maze"]
    critm = [r for r in maze if str(r.get("Type", "")).startswith("exp-crit")]
    fillm = [r for r in maze if str(r.get("Type", "")).startswith("exp-fill")]
    pracm = [r for r in maze if r.get("Type") == "practice"]
    lists = Counter(r.get("list") for r in critm)
    trials = {(r["item"], r["condition"]) for r in critm}
    L = list(lists)[0] if len(lists) == 1 else lists
    problems = []
    if len(lists) != 1: problems.append(f"list column not constant: {lists}")
    if len(trials) != 36: problems.append(f"{len(trials)} critical item-conditions")
    if len({i for i, c in trials}) != 36: problems.append("an item repeats")
    cc = Counter(c for i, c in trials)
    if set(cc.values()) != {6}: problems.append(f"conditions per list: {cc}")
    if any(group_of[t] != L for t in trials): problems.append("a trial's Group differs from logged list")
    # region words
    bad = 0
    for r in critm:
        s = crit[(r["item"], r["condition"])]["sentence"].split()
        pos = int(r["Parameter"])
        if s[pos] != r["Value"]: bad += 1
        for reg in ["idx_NAME", "idx_FROM", "idx_REVEAL"]:
            if int(r[reg]) == pos and s[pos] != r["Value"]: bad += 1
    if bad: problems.append(f"{bad} word/position mismatches")
    nfill = len({r.get("filler") for r in fillm})
    if nfill != 72: problems.append(f"{nfill} fillers")
    errs = sum(r.get("Correct") == "no" for r in maze)
    rts = [float(r["Reading time to first answer"]) for r in maze if r.get("Reading time to first answer") not in (None, "", "NA")]
    probe = [r for r in rows if r.get("PennElementName") == "qsel" and str(r.get("Type", "")).startswith("exp-")]
    forms = {r.get("PennElementName") + ":" + str(r.get("Parameter")) for r in rows if r.get("PennElementType") == "Html"}
    words_per_trial = defaultdict(int)
    for r in critm: words_per_trial[(r["item"], r["condition"])] += 1
    out.append(dict(list=L, maze_rows=len(maze), crit_trials=len(trials), fillers=nfill, practice=len({r.get('practice_id') for r in pracm}),
                    first_try_errors=errs, rt_rows=len(rts), probes=len(probe),
                    probe_correct=sum(r.get("qCorrect") == "yes" for r in probe),
                    forms=len(forms), problems=problems or "none"))
for o in out: print(o)
