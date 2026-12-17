#!/usr/bin/env python3
"""
Build the Conative x AFS Maze materials.

Outputs (all in ./out):
  items_frames.csv      one row per item set: the lexical frame
  items_long.csv        216 rows: 36 items x 6 conditions, PCIbex-ready
  fillers.csv           72 fillers with probes
  lists.csv             6 Latin-square lists (item, list -> condition, probe type)
  norming_plausibility.csv   declarative paraphrases for plausibility norming
  norming_instrument.csv     filler-as-instrument check
  norming_acceptability.csv  full-sentence acceptability (all 216 strings)
  norming_verbs.csv          verb list for corpus/elicitation conative-bias norming

v2 (2026-11-11): relative clauses; DP relativizer 'that' vs adjunct relativizer 'where' baseline.
Conditions (Filler x Continuation):
  that_at  : MATRIX the F that  the A was V-ing Adv at   NAME from TAIL   (critical)
  that_loc : MATRIX the F that  the A was V-ing Adv LocP NAME from TAIL   (adjunct-PP control)
  that_do  : MATRIX the F that  the A was Adv V-ing      NAME from TAIL   (DO filled-gap positive control)
  where_at : MATRIX the F where the A was V-ing Adv at   NAME from TAIL
  where_loc: MATRIX the F where the A was V-ing Adv LocP NAME from TAIL
  where_do : MATRIX the F where the A was Adv V-ing      NAME from TAIL
All six end identically (from TAIL), so every region is lexically crossed.
"""
import csv, os, random

random.seed(2026)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------------------
# 36 item frames
# fields: matrix (transitive matrix clause), agent, filler, verb_past, verb_ing, verb_base, adverb, name, locP, tail
# Requirements per frame (to be confirmed by norming):
#   V the FILLER   plausible (so the hyper-active DO gap is kept)      [P5]
#   V the FILLER at NAME  implausible (positional parse is blocked)    [P1]
#   V at NAME, V NAME  plausible                                         [P3,P4]
#   from the FILLER  plausible as the agent's vantage/source             [P6,P7]
#   FILLER is not a plausible instrument of V                            [instrument check]
# ---------------------------------------------------------------------------
FRAMES = [
 ("The ranger photographed", "arborist",   "stump",    "poked", "poking",     "poke",    "cautiously",  "Mark",  "beside", "before climbing down"),
 ("The deckhand recognized", "fisherman",  "raft",     "jabbed", "jabbing",    "jab",     "angrily",     "Carl",  "behind", "during the argument"),
 ("The referee inspected", "goalie",     "gate",     "kicked", "kicking",    "kick",    "angrily",     "Dave",  "beside", "after the match"),
 ("The trainer repaired", "boxer",      "railing",  "punched", "punching",   "punch",   "wildly",      "Steve", "beside", "during the warmup"),
 ("The bartender wiped down", "drunk",      "counter",  "slapped", "slapping",   "slap",    "loudly",      "Pete",  "beside", "before closing time"),
 ("The babysitter vacuumed", "toddler",    "couch",    "swatted", "swatting",   "swat",    "lazily",      "Joey",  "beside", "during the cartoon"),
 ("The waitress scrubbed", "cook",       "stove",    "smacked", "smacking",   "smack",   "loudly",      "Ray",   "behind", "during the dinner rush"),
 ("The neighbor painted", "farmer",     "fence",    "whacked", "whacking",   "whack",   "savagely",        "Paul",  "beside", "before the storm hit"),
 ("The guide marked", "climber",    "ledge",    "grabbed", "grabbing",   "grab",    "frantically", "Tom",   "below",  "while roping up"),
 ("The warden examined", "bear",       "log",      "clawed", "clawing",    "claw",    "furiously",   "Mike",  "beside", "before lumbering off"),
 ("The vet noticed", "cat",        "branch",   "swiped", "swiping",    "swipe",   "lazily",      "Tom",   "above",  "before jumping down"),
 ("The sheriff mended", "cowboy",     "fence",    "whipped", "whipping",   "whip",    "angrily",     "Luke",   "beside", "during the roundup"),
 ("The captain opened", "pirate",     "crate",    "stabbed", "stabbing",   "stab",    "wildly",      "Ned",   "behind", "during the brawl"),
 ("The foreman measured", "woodsman",   "log",      "hacked", "hacking",    "hack",    "fiercely",    "Owen",  "beside", "before the sheriff arrived"),
 ("The groundskeeper trimmed", "vandal",     "hedge",    "slashed", "slashing",   "slash",   "viciously",   "Ryan",  "behind", "before running off"),
 ("The owner replaced", "kitten",     "sofa",     "scratched", "scratching", "scratch", "playfully",   "Lily",  "beside", "after waking up"),
 ("The breeder cleaned", "puppy",      "rug",      "bit", "biting",       "bite",    "playfully",   "Sam",   "beside", "during the visit"),
 ("The farmer refilled", "rooster",    "trough",   "pecked", "pecking",    "peck",    "furiously",   "Sam",   "beside", "before feeding time"),
 ("The coach waxed", "skier",      "sled",     "swatted", "swatting",   "swat",    "impatiently", "Jane",   "behind", "before the race started"),
 ("The nurse wheeled", "patient",    "gurney",   "hit", "hitting",       "hit",     "weakly",      "Rosa",  "beside", "during the transfer"),
 ("The clerk returned", "shopper",    "cart",     "poked", "poking",     "poke",    "rudely",      "Lisa",  "beside", "in the checkout line"),
 ("The rancher weighed", "farmhand",   "bale",     "prodded", "prodding",   "prod",    "roughly",     "Jack",  "beside", "before the auction"),
 ("The owner hosed down", "dog",        "crate",    "pawed", "pawing",     "paw",     "eagerly",     "Emma",  "beside", "during the thunderstorm"),
 ("The farmer repainted", "goat",       "wagon",    "butted", "butting",    "butt",    "stubbornly",  "Amy",  "behind", "before breakfast"),
 ("The teacher pointed out", "monkey",     "branch",   "clawed", "clawing",    "claw",    "madly",    "Anna",  "beside", "during the field trip"),
 ("The lifeguard checked", "swimmer",    "rail",     "kicked", "kicking",    "kick",    "desperately", "Kate",  "beside", "after the wave hit"),
 ("The roofer steadied", "apprentice", "ladder",   "hammered", "hammering",  "hammer",  "angrily",     "Phil",  "beside", "before the lunch break"),
 ("The janitor polished", "student",    "desk",     "poked", "poking",     "poke",    "idly",        "Emily",   "beside", "during the lecture"),
 ("The umpire moved", "pitcher",    "bench",    "kicked", "kicking",    "kick",    "furiously",   "Jorge", "beside", "after the ejection"),
 ("The bouncer cleared", "brawler",    "bar",      "punched", "punching",   "punch",   "drunkenly",   "Vince", "beside", "before the cops came"),
 ("The producer adjusted", "comedian",   "podium",   "slapped", "slapping",   "slap",    "playfully",   "Dana",  "beside", "during the sketch"),
 ("The zookeeper hosed down", "gorilla",    "platform", "grabbed", "grabbing",   "grab",    "suddenly",    "Tim",   "beside", "before the feeding"),
 ("The trainer circled", "lion",       "boulder",  "swiped", "swiping",    "swipe",   "lazily",      "Chris", "beside", "during the show"),
 ("The host cleared", "toddler",    "table",    "jabbed", "jabbing",    "jab",     "gleefully",   "Noah",  "beside", "during dessert"),
 ("The scoutmaster folded", "camper",     "tent",     "whacked", "whacking",   "whack",   "clumsily",    "Ben",   "beside", "before sunrise"),
 ("The chef scrubbed", "dishwasher", "sink",     "smacked", "smacking",   "smack",   "angrily",     "Nick",  "beside", "after the shift ended"),
]
assert len(FRAMES) == 36

CONDS = ["that_at", "that_loc", "that_do", "where_at", "where_loc", "where_do"]


import random as _random
P_POOL = ["spoon", "ticket", "jacket", "wallet", "candle", "pencil", "carpet", "blanket", "basket", "napkin",
          "kettle", "mitten", "saddle", "helmet", "trumpet", "ribbon", "bucket", "puzzle", "pumpkin", "lantern",
          "teapot", "cushion", "magnet", "violin", "pebble", "cabinet", "goblet", "sweater", "locket", "beacon"]
V_POOL = ["slept", "knew", "grew", "flew", "sang", "swam", "rode", "wrote", "spoke", "chose", "froze",
          "woke", "drove", "fell", "began", "came", "ran", "ate", "gave", "took", "shook", "rang", "sank", "blew", "drank", "threw", "went", "sat", "wept", "dug", "hid", "swung", "crept"]
ADJ_POOL = ["cautious", "eager", "clumsy", "bitter", "gentle", "hollow", "narrow", "polite", "rapid", "sturdy",
            "timid", "vivid", "wary", "brisk", "crisp", "faint", "grim", "humble", "mellow", "nimble", "sour",
            "stale", "tense", "vague", "weary", "fierce", "shallow", "slender", "sleek", "tidy"]

def critical_draw(frame, words):
    """Per-item draws: P slot <- bare count noun; NAME <- finite past verb; FROM <- bare adjective;
    REVEAL <- finite past verb (different from NAME's). Avoid anything in the sentence and the adverb stem."""
    matrix, agent, filler, V, Ving, Vb, adv, name, locP, tail = frame
    item_key = f"{agent}|{filler}|{Vb}|{name}"
    rng = _random.Random(item_key)
    sent = {w.lower().strip(".,") for w in words}
    stem = adv[:-2] if adv.endswith("ly") else adv       # cautiously -> cautious
    def draw(pool, avoid):
        return rng.choice([w for w in pool if w not in avoid and not w.startswith(stem[:4])])
    p = draw(P_POOL, sent)
    n = draw(V_POOL, sent)
    f = draw(ADJ_POOL, sent | {stem})
    r = draw(V_POOL, sent | {n})
    idx_name = words.index(name) + 1
    return {idx_name - 1: p, idx_name: n, idx_name + 1: f, idx_name + 2: r}

def build(frame, cond):
    matrix, agent, filler, V, Ving, Vb, adv, name, locP, tail = frame
    A = f"the {agent}"
    rel, cont = cond.split("_")
    filler_type = "that" if rel == "that" else "where"
    head = f"{matrix} the {filler} {rel} {A} was"
    if cont == "at":
        vp = f"{Ving} {adv} at {name}"; P = "at"
    elif cont == "loc":
        vp = f"{Ving} {adv} {locP} {name}"; P = locP
    else:
        vp = f"{adv} {Ving} {name}"; P = ""
    s = f"{head} {vp} from {tail}."
    words = s.split()
    idx_name = words.index(name) + 1
    idx_from = idx_name + 1
    idx_reveal = idx_from + 1          # first word of TAIL; identical across all six conditions
    idx_P = idx_name - 1               # 'at' / locP / V-ing (in DO condition)
    idx_rel = len(matrix.split()) + 3  # relativizer: after MATRIX + "the FILLER" (word 6, or 7 with a two-word matrix verb)
    assert words[idx_rel-1] == rel
    regions = {
        "pos_rel": idx_rel, "pos_P": idx_P, "pos_name": idx_name, "pos_from": idx_from, "pos_reveal": idx_reveal,
        "w_P": words[idx_P-1], "w_name": name, "w_from": "from", "w_reveal": words[idx_reveal-1],
    }
    # Hand-set distractors for the four critical positions, drawn PER ITEM from category pools
    # (same draw for all six conditions of an item; different items get different words, so the
    # critical region carries no recognizable signature). Pools overlap with the non-critical
    # repair pools on purpose. All else 'AMAZE' (generated, then repaired by repair_distractors.py).
    crit_distractors = critical_draw(frame, words)
    distractors = []
    for i, w in enumerate(words, start=1):
        if i == 1:
            distractors.append("x-x")
        elif i in crit_distractors:
            distractors.append(crit_distractors[i])
        else:
            distractors.append("AMAZE")
    probe_filler = (f"Did {A} {Vb} the {filler}?", "No")        # interpretive probe (positional parse lingers -> 'Yes')
    probe_name   = (f"Did {A} {Vb} at {name}?" if cont != "do" else f"Did {A} {Vb} {name}?", "Yes")
    return dict(sentence=s, n_words=len(words), distractors=" ".join(distractors),
                filler_type=filler_type, continuation=cont, P=P,
                probe_filler_q=probe_filler[0], probe_filler_a=probe_filler[1],
                probe_name_q=probe_name[0], probe_name_a=probe_name[1], **regions)

# ---------------------------------------------------------------------------
# write frames
with open(os.path.join(OUT, "items_frames.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "matrix", "agent", "filler", "verb_past", "verb_ing", "verb_base", "adverb", "name", "locP", "tail"])
    for i, fr in enumerate(FRAMES, 1):
        w.writerow([i, *fr])

# write long items
rows = []
for i, fr in enumerate(FRAMES, 1):
    for c in CONDS:
        d = build(fr, c)
        d.update(item=i, condition=c, verb=fr[5])
        rows.append(d)
cols = ["item", "condition", "filler_type", "continuation", "verb", "P", "sentence", "n_words", "distractors",
        "pos_rel", "pos_P", "pos_name", "pos_from", "pos_reveal", "w_P", "w_name", "w_from", "w_reveal",
        "probe_filler_q", "probe_filler_a", "probe_name_q", "probe_name_a"]
with open(os.path.join(OUT, "items_long.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({k: r[k] for k in cols})

# ---------------------------------------------------------------------------
# Latin square: 6 lists. Probe type alternates by item parity and flips by list parity
# so each item gets the interpretive (filler) probe in exactly 3 of 6 lists.
with open(os.path.join(OUT, "lists.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["list", "item", "condition", "probe_type"])
    for L in range(6):
        for i in range(1, 37):
            cond = CONDS[(i - 1 + L) % 6]
            probe = "filler" if ((i + L) % 2 == 0) else "name"
            w.writerow([L + 1, i, cond, probe])

# ---------------------------------------------------------------------------
# Fillers: 72, five structural families, probes balanced Yes/No.
# F1 where/when relatives, no DP gap (18); F2 object relatives, early DO gap (18); F3 relatives with P-object/late gap (12);
# F4 declaratives with conative / intransitive V + PP (12); F5 relatives & misc (12)
FILLERS = [
 # ---- F1: where/when relatives with no DP gap (18) -- surface-match the where baseline
 ("F1", "The manager visited the office where the intern had finished the report before the meeting.", "Did the intern finish a report?", "Yes"),
 ("F1", "The pilot avoided the valley where the fog had settled overnight.", "Had the fog settled in a valley?", "Yes"),
 ("F1", "The dentist remembered the clinic where the patient had been treated as a child.", "Was the patient treated as an adult?", "No"),
 ("F1", "The librarian locked the room where the students had been studying all evening.", "Were the students studying?", "Yes"),
 ("F1", "The mechanic marked the stretch where the brakes had squealed on the highway.", "Did the brakes squeal on a dirt road?", "No"),
 ("F1", "The gardener covered the bed where the frost had killed the tomatoes.", "Did the frost kill the tomatoes?", "Yes"),
 ("F1", "The detective returned to the corner where the witness had noticed a blue van.", "Did the witness notice a red truck?", "No"),
 ("F1", "The conductor reserved the hall where the orchestra had rehearsed last spring.", "Did the orchestra rehearse last spring?", "Yes"),
 ("F1", "The tailor cleared the counter where the customer had tried on the jacket.", "Did the customer try on a jacket?", "Yes"),
 ("F1", "The ranger closed the trail where the hikers had run out of water.", "Did the hikers run out of food?", "No"),
 ("F1", "The professor recalled the summer when the lab had ordered new microscopes.", "Did the lab order microscopes?", "Yes"),
 ("F1", "The baker cleaned the oven where the pies had burned that morning.", "Did the pies burn?", "Yes"),
 ("F1", "The coach remembered the game when the goalie had injured her knee.", "Did the goalie injure her elbow?", "No"),
 ("F1", "The realtor showed the basement where the pipe had leaked during the winter.", "Did the pipe leak in the attic?", "No"),
 ("F1", "The waiter cleared the table where the couple had lingered over coffee.", "Did the couple linger over coffee?", "Yes"),
 ("F1", "The sailor watched the cove where the tide had turned before midnight.", "Did the tide turn before midnight?", "Yes"),
 ("F1", "The nurse checked the ward where the child had slept since breakfast.", "Had the child been awake since breakfast?", "No"),
 ("F1", "The editor missed the week when the columnist had worked from home.", "Did the columnist work from home?", "Yes"),
 # ---- F2: object relatives with an early direct-object gap (18)
 ("F2", "The manager praised the report that the intern had finished before the meeting.", "Did the intern finish a report?", "Yes"),
 ("F2", "The pilot requested the runway that the tower had cleared for landing.", "Did the tower clear a runway?", "Yes"),
 ("F2", "The dentist repaired the tooth that the patient had chipped on the popcorn.", "Did the patient chip a tooth on candy?", "No"),
 ("F2", "The librarian ordered the novel that the students had chosen for the summer.", "Did the students choose a novel?", "Yes"),
 ("F2", "The mechanic inspected the tire that the driver had replaced last spring.", "Did the driver replace a tire?", "Yes"),
 ("F2", "The gardener watered the seeds that the neighbor had planted along the fence.", "Did the neighbor plant seeds along a wall?", "No"),
 ("F2", "The detective photographed the window that the burglar had forced open that night.", "Did the burglar force a door?", "No"),
 ("F2", "The conductor admired the sonata that the pianist had performed at the gala.", "Was the sonata performed at a gala?", "Yes"),
 ("F2", "The tailor measured the fabric that the bride had picked for the lining.", "Did the bride pick a fabric?", "Yes"),
 ("F2", "The ranger mapped the trail that the scouts had taken to the summit.", "Did the scouts take a trail to a lake?", "No"),
 ("F2", "The professor defended the article that the committee had rejected without review.", "Did the committee reject an article?", "Yes"),
 ("F2", "The baker boxed the cake that the customer had ordered for the wedding.", "Was the cake for a birthday?", "No"),
 ("F2", "The coach repeated the drill that the team had skipped during practice.", "Did the team skip a drill?", "Yes"),
 ("F2", "The realtor relisted the house that the couple had toured on Sunday.", "Did the couple tour a house on Sunday?", "Yes"),
 ("F2", "The waiter recommended the wine that the critic had praised in the review.", "Did the critic praise a dessert?", "No"),
 ("F2", "The sailor untangled the rope that the deckhand had coiled on the bow.", "Did the deckhand coil a rope?", "Yes"),
 ("F2", "The nurse identified the pill that the child had swallowed by accident.", "Did the child swallow a coin?", "No"),
 ("F2", "The editor approved the headline that the columnist had rewritten overnight.", "Did the columnist rewrite a headline?", "Yes"),
 # ---- F3: relatives with a P-object or late gap (12) -- late gaps are not unique to critical items
 ("F3", "The manager found the drawer that the intern had left the signed contract in.", "Was there a signed contract?", "Yes"),
 ("F3", "The pilot circled the ridge that the fog was finally lifting from.", "Was the fog lifting?", "Yes"),
 ("F3", "The dentist called the office that the patient had canceled twice from.", "Did the patient cancel once?", "No"),
 ("F3", "The librarian lowered the shelf that the toddler had pulled the books from.", "Did the toddler pull books from a shelf?", "Yes"),
 ("F3", "The mechanic phoned the garage that the truck had been towed to after the crash.", "Was the truck towed after a crash?", "Yes"),
 ("F3", "The gardener replaced the pot that the fern had been growing in all winter.", "Had the fern been growing in a pot?", "Yes"),
 ("F3", "The detective searched the alley that the suspect had slipped into after the robbery.", "Did the suspect slip into a shop?", "No"),
 ("F3", "The conductor rearranged the row that the violas had been seated in during the recording.", "Were the cellos rearranged?", "No"),
 ("F3", "The tailor emptied the drawer that the buttons had been stored in since June.", "Were the buttons stored in a jar?", "No"),
 ("F3", "The ranger repaired the cabin that the campers had stayed in over the weekend.", "Did the campers stay in a cabin?", "Yes"),
 ("F3", "The professor contacted the agency that the grant had been submitted to in March.", "Was the grant submitted in March?", "Yes"),
 ("F3", "The baker wiped the shelf that the yeast had been sitting on all week.", "Had the yeast been in the freezer?", "No"),
 # ---- F4: declaratives with conative or intransitive verb + PP (12)
 ("F4", "The old dog snapped lazily at the flies that hovered over the porch.", "Did the dog snap at flies?", "Yes"),
 ("F4", "The toddler grabbed eagerly at the balloons drifting above the stroller.", "Was the toddler grabbing at balloons?", "Yes"),
 ("F4", "The goalie kicked furiously at the turf after the second goal.", "Did the goalie kick at the ball?", "No"),
 ("F4", "The sparrow pecked busily at the crumbs beneath the picnic table.", "Were the crumbs under a bench?", "No"),
 ("F4", "The cook chopped steadily at the onions while the broth simmered.", "Was the cook chopping onions?", "Yes"),
 ("F4", "The climber clutched desperately at the rope as the ledge gave way.", "Did the ledge give way?", "Yes"),
 ("F4", "The kitten swiped playfully at the yarn dangling from the chair.", "Was the yarn dangling from a lamp?", "No"),
 ("F4", "The boxer punched wildly at the air after the bell rang.", "Did the boxer punch at the air?", "Yes"),
 ("F4", "The patient tugged weakly at the blanket during the long night.", "Did the patient tug at a pillow?", "No"),
 ("F4", "The farmer hacked angrily at the frozen ground before giving up.", "Was the ground frozen?", "Yes"),
 ("F4", "The guard glared silently at the tourists from behind the gate.", "Did the guard glare at the tourists?", "Yes"),
 ("F4", "The puppy nibbled happily at the corner of the sofa cushion.", "Was the puppy nibbling at a shoe?", "No"),
 # ---- F5: relative clauses and other long dependencies (12)
 ("F5", "The violin that the student borrowed from the school needed new strings.", "Did the violin need new strings?", "Yes"),
 ("F5", "The ladder that the painter leaned against the wall slid onto the lawn.", "Did the ladder slide onto the lawn?", "Yes"),
 ("F5", "The recipe that the chef scribbled on a napkin called for saffron.", "Did the recipe call for cinnamon?", "No"),
 ("F5", "The reporter who the senator had avoided for months finally got an interview.", "Did the reporter get an interview?", "Yes"),
 ("F5", "The bridge that the engineers inspected last fall will close for repairs.", "Was the bridge inspected last spring?", "No"),
 ("F5", "The puppy that the family adopted from the shelter chewed every slipper.", "Did the puppy chew the slippers?", "Yes"),
 ("F5", "The mural that the students painted on the gym wall won a state award.", "Was the mural painted on the library wall?", "No"),
 ("F5", "The lawyer who the jury trusted most spoke for less than ten minutes.", "Did the lawyer speak for over an hour?", "No"),
 ("F5", "The canoe that the campers dragged onto the beach had a cracked hull.", "Did the canoe have a cracked hull?", "Yes"),
 ("F5", "The telescope that the club bought with the grant arrived without a lens.", "Did the telescope arrive without a lens?", "Yes"),
 ("F5", "The sweater that the grandmother knitted for the twins was far too large.", "Was the sweater too small?", "No"),
 ("F5", "The cellist who the conductor praised at the gala had never studied abroad.", "Had the cellist studied abroad?", "No"),
]
assert len(FILLERS) == 72, len(FILLERS)
yes = sum(1 for f in FILLERS if f[3] == "Yes")
assert 30 <= yes <= 42, yes
with open(os.path.join(OUT, "fillers.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["filler_id", "family", "sentence", "n_words", "distractors", "probe_q", "probe_a"])
    for k, (fam, s, q, a) in enumerate(FILLERS, 1):
        n = len(s.split())
        w.writerow([f"F{k:02d}", fam, s, n, " ".join(["x-x"] + ["AMAZE"] * (n - 1)), q, a])

# ---------------------------------------------------------------------------
# Norming battery
with open(os.path.join(OUT, "norming_plausibility.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "probe", "sentence", "criterion", "rationale"])
    for i, (matrix, agent, filler, V, Ving, Vb, adv, name, locP, tail) in enumerate(FRAMES, 1):
        A = f"The {agent}"
        w.writerow([i, "P1_DO_at",     f"{A} {V} the {filler} at {name}.",          "<= 3.0", "positional parse of that_at must be implausible (rescue blocked)"])
        w.writerow([i, "P2_DO_loc",    f"{A} {V} the {filler} {locP} {name}.",      ">= 4.5", "positional parse of that_loc must be plausible (control is a true baseline)"])
        w.writerow([i, "P3_conative",  f"{A} {V} at {name}.",                       ">= 5.0", "conative frame with animate target is natural"])
        w.writerow([i, "P4_DO_name",   f"{A} {V} {name}.",                          ">= 5.0", "DO control with animate object is natural"])
        w.writerow([i, "P5_DO_filler", f"{A} {V} the {filler}.",                    ">= 4.5", "filler is a plausible object: parser should keep the DO gap"])
        w.writerow([i, "P6_final_at",  f"{A} {V} at {name} from the {filler}.",     ">= 5.0", "intended final interpretation of that_at / where_at"])
        w.writerow([i, "P7_final_do",  f"{A} {V} {name} from the {filler}.",        ">= 5.0", "intended final interpretation of that_do / where_do"])
        w.writerow([i, "P8_final_loc", f"{A} {V} {locP} {name} from the {filler}.", ">= 4.0", "object-deletion reading needed for that_loc / where_loc"])

with open(os.path.join(OUT, "norming_instrument.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "question", "criterion"])
    for i, (matrix, agent, filler, V, Ving, Vb, adv, name, locP, tail) in enumerate(FRAMES, 1):
        w.writerow([i, f"How easily could someone {Vb} something with a {filler}?", "<= 2.5 (blocks the instrument/directional rescue: '{V} the {filler} at {name}' = aim the filler)"])

with open(os.path.join(OUT, "norming_acceptability.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "condition", "sentence", "criterion"])
    for r in rows:
        w.writerow([r["item"], r["condition"], r["sentence"], ">= 4.0 mean; no condition more than 1.0 below its own filler_type mean"])

verbs = sorted({fr[5] for fr in FRAMES})
with open(os.path.join(OUT, "norming_verbs.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["verb_base", "n_items", "corpus_V_NP", "corpus_V_at_NP", "conative_bias", "elicited_at_rate", "note"])
    for v in verbs:
        n = sum(1 for fr in FRAMES if fr[5] == v)
        w.writerow([v, n, "", "", "", "", "fill corpus_* from COCA (V + NP vs V + at + NP, same sense); conative_bias = at/(at+NP); elicited_at_rate from completion task"])

print("items:", len(rows), "fillers:", len(FILLERS), "verbs:", len(verbs), "yes-probes in fillers:", yes)
for c in CONDS:
    print(c, "->", next(r["sentence"] for r in rows if r["condition"] == c and r["item"] == 1))
