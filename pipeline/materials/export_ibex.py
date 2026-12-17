#!/usr/bin/env python3
"""
Final step: turn the repaired Maze exports into the lagomorph-leveret PCIbex CSVs.

  python3 export_ibex.py --items out/maze/items_maze.csv --fillers out/maze/fillers_maze.csv \
      --template out/items_long.csv --outdir out/ibex

Writes out/ibex/critical.csv and out/ibex/fillers.csv in the repo's column format
(chunk_includes/), plus out/ibex/export_report.txt.

Besides reformatting, it removes two surface cues that would let a reader pick the
correct word without parsing:
  1. Case. Where the real word is capitalized (names; months/days in fillers), the
     distractor is capitalized too ('Mark' / 'Ran' rather than 'Mark' / 'ran').
     Verb distractors that read as names once capitalized (Ran, Sang) are swapped for
     another past form, with the same replacement in all six conditions of an item.
  2. Punctuation. Trailing punctuation on the real word (the sentence-final period)
     is copied onto its distractor.
It also writes the first distractor as 'x-x-x', as main.js expects.
"""
import argparse, csv, os, random, re
from collections import defaultdict, Counter

# capitalized, these read as given names or surnames
# (also nouns or kin terms that capitalized can stand in for a name: Ate (Tagalog "older sister"), Fell, Spoke, Drove, Woke, Sat)
NAMELIKE = {"ran", "sang", "rose", "will", "mark", "drew", "bill", "may", "sue", "pat", "art", "jack", "rob",
            "ate", "fell", "woke", "spoke", "drove", "sat"}
PAST_FOR_NAME = ["slept", "knew", "grew", "flew", "swam", "rode", "wrote", "chose", "froze", "began", "came",
                 "gave", "took", "shook", "sank", "blew", "drank", "threw", "went", "wept", "dug", "hid",
                 "swung", "crept"]
FAMILY = {"F1": ("F1_where_nogap", "F1 where/when no-gap"),
          "F2": ("F2_orc_early", "F2 object RC early gap"),
          "F3": ("F3_rc_lategap", "F3 RC P-object/late gap"),
          "F4": ("F4_decl_pp", "F4 conative/intransitive declarative"),
          "F5": ("F5_rc_misc", "F5 relatives and long dependencies")}
GROUPS = "ABCDEF"
PUNCT = re.compile(r"([.,;:!?]+)$")

def fix_surface(words, dis, rng_key, sentence_avoid):
    """Return (new distractor list, list of change descriptions)."""
    out, notes = list(dis), []
    out[0] = "x-x-x"
    for i in range(1, len(words)):
        w, d = words[i], out[i]
        m = PUNCT.search(w)
        core_w = PUNCT.sub("", w)
        core_d = PUNCT.sub("", d)
        if core_w[:1].isupper():
            if core_d.lower() in NAMELIKE:
                avoid = sentence_avoid | {PUNCT.sub("", x).lower() for x in out}
                rng = random.Random(f"{rng_key}|{core_w}")   # keyed on the word, not its position (DO shifts it)
                new = rng.choice([v for v in PAST_FOR_NAME if v not in avoid])
                notes.append(f"pos {i+1}: '{core_d}' reads as a name; -> '{new}'")
                core_d = new
            core_d = core_d[:1].upper() + core_d[1:]
        new = core_d + (m.group(1) if m else "")
        if new != d and i > 0:
            notes.append(f"pos {i+1}: '{d}' -> '{new}'")
        out[i] = new
    return out, notes

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True); ap.add_argument("--fillers", required=True)
    ap.add_argument("--template", required=True); ap.add_argument("--outdir", default="out/ibex")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    tmpl = {(r["item"], r["condition"]): r for r in csv.DictReader(open(a.template, newline=""))}
    report = []

    # ---- critical
    rows = list(csv.DictReader(open(a.items, newline="")))
    seen = {}
    for r in rows:
        k = (r["item"], r["condition"])
        assert k not in seen, f"item x condition appears twice: {k}"
        seen[k] = r
    assert len(seen) == 216, len(seen)
    # avoid list pooled over all six conditions of an item, so replacements agree across conditions
    pool_avoid = defaultdict(set)
    for (item, cond), r in seen.items():
        pool_avoid[item] |= {PUNCT.sub("", x).lower() for x in r["sentence"].split() + r["distractors"].split()}
    crit = []
    for (item, cond), r in sorted(seen.items(), key=lambda kv: (int(kv[0][0]), kv[0][1])):
        t = tmpl[(item, cond)]
        assert r["sentence"] == t["sentence"], f"sentence differs from template: {item} {cond}"
        words, dis = r["sentence"].split(), r["distractors"].split()
        assert len(words) == len(dis)
        new, notes = fix_surface(words, dis, f"item{item}", pool_avoid[item])
        report += [f"item {item} {cond}: {n}" for n in notes]
        cont = r["continuation"]
        z = lambda c: str(int(r[c]) - 1)
        crit.append({
            "label": f"exp-crit-{cond}", "Group": GROUPS[int(r["group"]) - 1], "item": item, "condition": cond,
            "relativizer": r["filler_type"], "continuation": cont, "verb": t["verb"],
            "sentence": r["sentence"], "distractor": " ".join(new),
            "idx_P": "NA" if cont == "do" else z("pos_P"), "idx_NAME": z("pos_name"),
            "idx_FROM": z("pos_from"), "idx_REVEAL": z("pos_reveal"),
            "question": r["probe_q"], "answer": r["probe_a"]})
    # same replacement across conditions of an item at shared-prefix positions is guaranteed by the
    # per-item seed; check NAME distractors agree within item
    by_item = defaultdict(set)
    for c in crit:
        by_item[c["item"]].add(c["distractor"].split()[int(c["idx_NAME"])])
    bad = {i: s for i, s in by_item.items() if len(s) > 1}
    assert not bad, f"NAME distractor differs across conditions: {bad}"
    cols = ["label", "Group", "item", "condition", "relativizer", "continuation", "verb", "sentence", "distractor",
            "idx_P", "idx_NAME", "idx_FROM", "idx_REVEAL", "question", "answer"]
    with open(os.path.join(a.outdir, "critical.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(crit)

    # ---- fillers
    frows = list(csv.DictReader(open(a.fillers, newline="")))
    count = Counter(); fout = []
    for r in frows:
        fam = r["family"]; count[fam] += 1
        words, dis = r["sentence"].split(), r["distractors"].split()
        assert len(words) == len(dis)
        new, notes = fix_surface(words, dis, r["filler_id"], {PUNCT.sub("", w).lower() for w in words})
        report += [f"filler {r['filler_id']}: {n}" for n in notes if "->" in n and "'" in n and "pos" in n and "x-x" not in n]
        tag, desc = FAMILY[fam]
        fout.append({"label": f"exp-fill-{tag}", "filler": f"{fam}-{count[fam]:02d}", "type": desc,
                     "sentence": r["sentence"], "distractor": " ".join(new),
                     "question": r["probe_q"], "answer": r["probe_a"]})
    with open(os.path.join(a.outdir, "fillers.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["label", "filler", "type", "sentence", "distractor", "question", "answer"])
        w.writeheader(); w.writerows(fout)

    # ---- checks
    problems = []
    for c in crit + fout:
        ws, ds = c["sentence"].split(), c["distractor"].split()
        if len(ws) != len(ds): problems.append(f"length {c['label']}")
        if ds[0] != "x-x-x": problems.append(f"first token {c['label']}")
        for w_, d_ in zip(ws[1:], ds[1:]):
            if PUNCT.sub("", w_).lower() == PUNCT.sub("", d_).lower(): problems.append(f"distractor equals word: {w_}")
            if w_[:1].isupper() != d_[:1].isupper(): problems.append(f"case mismatch: {w_}/{d_}")
            if (PUNCT.search(w_) or [None])[0] != (PUNCT.search(d_) or [None])[0]: problems.append(f"punct mismatch: {w_}/{d_}")
        if len(ds) != len(set(x.lower() for x in ds)): problems.append(f"duplicate distractor in {c['label']} {c.get('item', c.get('filler'))}")
    g = Counter((c["Group"], c["condition"]) for c in crit)
    if set(g.values()) != {6} or len(g) != 36: problems.append(f"Latin square unbalanced: {g}")
    yes_c = sum(c["answer"] == "Yes" for c in crit); yes_f = sum(c["answer"] == "Yes" for c in fout)
    summary = [f"critical rows: {len(crit)}  (6 groups x 36 items; each group has 6 items per condition)",
               f"filler rows: {len(fout)}",
               f"Yes answers: critical {yes_c}/216, fillers {yes_f}/72; per list ~{yes_c/6 + yes_f:.0f}/108",
               f"surface fixes: {len(report)}", f"problems: {len(problems)}"] + problems
    with open(os.path.join(a.outdir, "export_report.txt"), "w") as f:
        f.write("\n".join(summary) + "\n\n" + "\n".join(report) + "\n")
    print("\n".join(summary))

if __name__ == "__main__":
    main()
