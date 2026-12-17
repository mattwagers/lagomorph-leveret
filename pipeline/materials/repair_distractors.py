#!/usr/bin/env python3
"""
Slot-aware repair of A-maze distractors (second pass after postprocess_amaze.py).

The GPT-2 fallbacks are part-of-speech-plausible but often grammatical in context:
  'The ranger photographed [and]'      coordination               -> real continuation
  'the [renal]'                         prenominal adjective       -> real continuation
  'was [midrange]'                      predicate nominal          -> real continuation
  'was poking [remission]'              direct object              -> real continuation
  'The [rented]'                        prenominal participle      -> real continuation
A Maze distractor must be impossible given the left context, so the slot decides the pool:
  after a determiner (the/a/an/poss)        -> CLOSED (and, or, than, because ...)   'the because'
  anything after a relativizer/wh           -> CLOSED                                 'that unless'
  determiner elsewhere (after V or P)       -> VERB_PAST (knew, sat, grew ...)        'photographed knew'
  after was/were/been/is/are                -> PAST_ONLY (past != participle)        'was drove'
  after had/has/have                        -> CLOSED                                 'had because'
  after a V-ing or a past-tense verb        -> VERB_PAST                              'poking grew'
  after a preposition                       -> VERB_PAST                              'before fell'
  sentence-initial 'The' subject slot       -> CLOSED                                 'The although'
  verb slot after the subject noun          -> keep generated unless closed-class or verb-like; else NOUN pool
  hand-set positions                        -> untouched
Everything else keeps the generated distractor unless it is closed-class or appears in the sentence.
Then shared-prefix unification is re-applied within item.

Usage: python3 repair_distractors.py --items items_maze.csv --fillers fillers_maze.csv --outdir repaired
"""
import argparse, csv, os, random
from collections import defaultdict

VERB_PAST = ["knew", "sat", "grew", "threw", "flew", "drank", "sang", "swam", "rode", "wrote", "spoke", "broke",
             "chose", "froze", "woke", "drove", "fell", "held", "kept", "met", "wore", "began", "forgot", "became",
             "brought", "bought", "caught", "taught", "thought", "sought", "fought", "stood", "came", "ran", "ate",
             "gave", "took", "shook", "rang", "sank"]
# past forms that are NOT also participles: safe after was/were/been ('was drove' is impossible, 'was brought' is not)
PAST_ONLY = ["knew", "grew", "threw", "flew", "drank", "sang", "swam", "rode", "wrote", "spoke", "chose",
             "froze", "woke", "drove", "fell", "began", "forgot", "became", "came", "ran", "ate", "gave", "took",
             "shook", "rang", "sank", "did", "blew", "arose"]
CLOSED = ["and", "or", "nor", "than", "because", "although", "unless", "whether", "yet", "whereas", "nevertheless", "also"]
# after a head noun a coordinator is grammatical ("the sofa and ..."), so the relativizer slot gets subordinators only
SUBORD = ["because", "although", "unless", "whereas", "whether", "lest", "albeit", "nevertheless"]
NOUN = ["justice", "laughter", "stadium", "engine", "pasture", "shower", "coral", "retirement", "conquest", "preschool",
        "inflammation", "resistor", "piety", "puberty", "velvet", "gravel", "cinnamon", "harbor", "lantern", "marble"]
DETS = {"the", "a", "an", "his", "her", "their", "its", "our", "my", "your"}
RELS = {"that", "which", "who", "whom", "where", "when", "whose"}
COPULA = {"was", "were", "been", "is", "are", "being"}
PERF = {"had", "has", "have"}
ADJ = {"new", "old", "blue", "second", "frozen", "long", "signed", "cracked", "picnic", "sofa", "gym", "state", "ten", "dotted", "heavy", "dull", "rolled"}
PREPS = {"at", "from", "before", "during", "after", "in", "on", "over", "above", "beneath", "below", "behind",
         "beside", "near", "with", "of", "to", "for", "by", "as", "than", "into", "onto", "against", "since",
         "without", "about", "along", "under", "out", "up", "down"}
IRREG_PAST = set(VERB_PAST) | {"went", "slept", "left", "lost", "won", "paid", "sold", "told", "bit", "hit", "said",
                               "made", "found", "got", "put", "cut", "let", "read", "set", "shut", "spread"}

def is_verb_like(w):
    w = w.lower()
    return w in IRREG_PAST or w.endswith("ed") or w.endswith("ing")

def pick(pool, rng, avoid):
    cands = [w for w in pool if w not in avoid]
    return rng.choice(cands) if cands else rng.choice(pool)

def repair_sentence(words, dis, hand_positions, rng, log, tag):
    lw = {w.lower().strip(".,") for w in words}
    out = list(dis)
    pools_used = {}
    for i, (w, d) in enumerate(zip(words, dis)):
        if i == 0 or (i + 1) in hand_positions:
            continue
        cur = w.lower().strip(".,")
        prev = words[i - 1].lower().strip(".,")
        avoid = lw | {x.lower() for x in out[:i]} | {out[h - 1].lower() for h in hand_positions if h - 1 < len(out)}   # prefix + critical words: identical left contexts draw identically
        rule, pool = None, None
        if prev in DETS or prev in ADJ:
            rule, pool = "after-determiner/adjective", CLOSED
        elif cur in RELS:
            rule, pool = "relativizer-slot", SUBORD             # 'the flies because'; a verb after the head noun is a clause
        elif prev in RELS:
            rule, pool = "after-relativizer", CLOSED            # 'that because'; a verb here would be a subject relative
        elif cur in DETS:
            rule, pool = "determiner-after-V/P", VERB_PAST
        elif prev in COPULA:
            rule, pool = "after-copula/aux", PAST_ONLY
        elif prev in PERF:
            rule, pool = "after-have", CLOSED
        elif prev.endswith("ing") or prev in IRREG_PAST or prev.endswith("ed") or (prev.endswith("en") and len(prev) > 4):
            rule, pool = "after-verb", VERB_PAST
        elif prev in PREPS:
            rule, pool = "after-preposition", VERB_PAST
        elif i == 1 and words[0].lower() == "the":
            rule, pool = "subject-slot", CLOSED
        elif i == 2 and words[0].lower() == "the":
            rule, pool = "verb-slot", NOUN                       # 'The manager justice': a bare noun cannot follow the subject
        if rule is None:
            # generic hygiene: closed-class or in-sentence distractors are replaced by a past verb
            if d.lower() in {"and", "to", "of", "are", "is", "be", "been", "have", "we", "you", "me", "in", "on"} or d.lower() in lw:
                rule, pool = "hygiene", VERB_PAST
        if rule is not None:
            pools_used[i] = pool
            # seed by left context so identical prefixes across conditions draw identically
            rng = random.Random(f"{tag.split(':')[0]}|{i}|{' '.join(words[:i])}")
            new = pick(pool, rng, avoid)
            if new.lower() != d.lower():
                log.append((tag, i + 1, w, d, new, rule))
                out[i] = new
    return out, pools_used

def dedupe(words, out, pools_used, hand_positions, tag, log):
    """Redraw the later occurrence of any within-sentence duplicate, preferring repaired positions."""
    seen = {}
    for i, d in enumerate(out):
        k = d.lower()
        if k in seen and k != "x-x":
            j = i if i in pools_used else (seen[k] if seen[k] in pools_used else None)
            if j is not None and (j + 1) not in hand_positions:
                avoid = {w.lower().strip(".,") for w in words} | {x.lower() for x in out}
                rng = random.Random(f"{tag}|dedupe|{j}")
                new = pick(pools_used[j], rng, avoid)
                log.append((tag, j + 1, words[j], out[j], new, "dedupe"))
                out[j] = new
        seen.setdefault(k, i)
    return out

def unify(by_cond):
    """by_cond: {cond: {'words':[...], 'dis':[...]}}; copy distractor across identical left contexts."""
    n = max(len(c["words"]) for c in by_cond.values())
    for i in range(n):
        groups = defaultdict(list)
        for cname, c in by_cond.items():
            if i < len(c["words"]):
                groups[tuple(c["words"][:i + 1])].append(cname)
        for members in groups.values():
            ref = by_cond[members[0]]["dis"][i]
            for m in members[1:]:
                by_cond[m]["dis"][i] = ref

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True); ap.add_argument("--fillers", required=True)
    ap.add_argument("--outdir", default="repaired"); ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--template", default=None, help="items_long.csv: re-splice its per-item critical distractors (use after regenerating the template)")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    log = []

    items = list(csv.DictReader(open(a.items, newline="")))
    tmpl = {}
    if a.template:
        for t in csv.DictReader(open(a.template, newline="")):
            tmpl[(t["item"], t["condition"])] = t["distractors"].split()
    by_item = defaultdict(dict)
    for r in items:
        rng = random.Random(a.seed * 1000 + int(r["item"]))      # same draws for all conditions of an item
        words = r["sentence"].split(); dis = r["distractors"].split()
        hand = {int(r[k]) for k in ("pos_P", "pos_name", "pos_from", "pos_reveal")}
        if tmpl:
            td = tmpl[(r["item"], r["condition"])]
            for pos in hand:
                if dis[pos - 1] != td[pos - 1]:
                    log.append((f"item{r['item']}:{r['condition']}", pos, words[pos - 1], dis[pos - 1], td[pos - 1], "critical-template"))
                    dis[pos - 1] = td[pos - 1]
        new, pools_used = repair_sentence(words, dis, hand, rng, log, f"item{r['item']}:{r['condition']}")
        by_item[int(r["item"])][r["condition"]] = {"words": words, "dis": new, "row": r, "pools": pools_used, "hand": hand}
    for item, conds in by_item.items():
        unify(conds)
        for cname, c in conds.items():
            c["dis"] = dedupe(c["words"], c["dis"], c["pools"], c["hand"], f"item{item}:{cname}", log)
    with open(os.path.join(a.outdir, "items_maze.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=items[0].keys()); w.writeheader()
        for r in items:
            r = dict(r); r["distractors"] = " ".join(by_item[int(r["item"])][r["condition"]]["dis"]); w.writerow(r)

    fillers = list(csv.DictReader(open(a.fillers, newline="")))
    with open(os.path.join(a.outdir, "fillers_maze.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fillers[0].keys()); w.writeheader()
        for k, r in enumerate(fillers):
            rng = random.Random(a.seed * 1000 + 500 + k)
            words = r["sentence"].split(); dis = r["distractors"].split()
            new, pools_used = repair_sentence(words, dis, set(), rng, log, r["filler_id"])
            new = dedupe(words, new, pools_used, set(), r["filler_id"], log)
            r = dict(r); r["distractors"] = " ".join(new); w.writerow(r)

    with open(os.path.join(a.outdir, "repair_log.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["where", "position", "word", "old", "new", "rule"]); w.writerows(log)
    rules = defaultdict(int)
    for *_, rule in log: rules[rule] += 1
    print(f"replaced {len(log)} distractors; by rule: {dict(rules)}")

if __name__ == "__main__":
    main()
