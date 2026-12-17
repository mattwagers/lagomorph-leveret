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

Conditions (Filler x Continuation):
  wh_at    : which F  the A  V Adv at   NAME from        TAIL   (critical)
  wh_loc   : which F  the A  V Adv LocP NAME from        TAIL   (adjunct-PP control)
  wh_do    : which F  the A  Adv V      NAME from        TAIL   (DO filled-gap positive control)
  wheth_at : whether  the A  V Adv at   NAME from the F  TAIL
  wheth_loc: whether  the A  V Adv LocP NAME from the F  TAIL
  wheth_do : whether  the A  Adv V      NAME from the F  TAIL
"""
import csv, os, random

random.seed(2026)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------------------
# 36 item frames
# fields: matrix, agent, filler, verb_past, verb_base, adverb, name, locP, tail
# Requirements per frame (to be confirmed by norming):
#   V the FILLER   plausible (so the hyper-active DO gap is kept)      [P5]
#   V the FILLER at NAME  implausible (positional parse is blocked)    [P1]
#   V at NAME, V NAME  plausible                                         [P3,P4]
#   from the FILLER  plausible as the agent's vantage/source             [P6,P7]
#   FILLER is not a plausible instrument of V                            [instrument check]
# ---------------------------------------------------------------------------
FRAMES = [
 ("The ranger asked",        "arborist",   "stump",    "poked",     "poke",    "cautiously",  "Mark",  "beside", "before climbing down"),
 ("The deckhand wondered",   "fisherman",  "raft",     "jabbed",    "jab",     "angrily",     "Carl",  "behind", "during the argument"),
 ("The referee asked",       "goalie",     "gate",     "kicked",    "kick",    "angrily",     "Dave",  "beside", "after the match"),
 ("The trainer wondered",    "boxer",      "railing",  "punched",   "punch",   "wildly",      "Steve", "beside", "during the warmup"),
 ("The bartender asked",     "drunk",      "counter",  "slapped",   "slap",    "loudly",      "Pete",  "beside", "before closing time"),
 ("The babysitter wondered", "toddler",    "couch",    "swatted",   "swat",    "lazily",      "Joey",  "beside", "during the cartoon"),
 ("The waitress asked",      "cook",       "stove",    "smacked",   "smack",   "loudly",      "Ray",   "behind", "during the dinner rush"),
 ("The neighbor wondered",   "farmer",     "fence",    "whacked",   "whack",   "savagely",        "Earl",  "beside", "before the storm hit"),
 ("The guide asked",         "climber",    "ledge",    "grabbed",   "grab",    "frantically", "Tom",   "below",  "while roping up"),
 ("The warden wondered",     "bear",       "log",      "clawed",    "claw",    "furiously",   "Hank",  "beside", "before lumbering off"),
 ("The vet asked",           "cat",        "branch",   "swiped",    "swipe",   "lazily",      "Tom",   "above",  "before jumping down"),
 ("The sheriff wondered",    "cowboy",     "fence",    "whipped",   "whip",    "angrily",     "Jed",   "beside", "during the roundup"),
 ("The captain asked",       "pirate",     "crate",    "stabbed",   "stab",    "wildly",      "Ned",   "behind", "during the brawl"),
 ("The foreman wondered",    "woodsman",   "log",      "hacked",    "hack",    "fiercely",    "Owen",  "beside", "before the sheriff arrived"),
 ("The groundskeeper asked", "vandal",     "hedge",    "slashed",   "slash",   "viciously",   "Neil",  "behind", "before running off"),
 ("The owner wondered",      "kitten",     "sofa",     "scratched", "scratch", "playfully",   "Lily",  "beside", "after waking up"),
 ("The breeder asked",       "puppy",      "rug",      "bit",       "bite",    "playfully",   "Sam",   "beside", "during the visit"),
 ("The farmer wondered",     "rooster",    "trough",   "pecked",    "peck",    "furiously",   "Sam",   "beside", "before feeding time"),
 ("The coach asked",         "skier",      "sled",     "swatted",   "swat",    "impatiently", "Ann",   "behind", "before the race started"),
 ("The nurse wondered",      "patient",    "gurney",   "hit",       "hit",     "weakly",      "Rosa",  "beside", "during the transfer"),
 ("The clerk asked",         "shopper",    "cart",     "poked",     "poke",    "rudely",      "Gina",  "beside", "in the checkout line"),
 ("The rancher wondered",    "farmhand",   "bale",     "prodded",   "prod",    "roughly",     "Walt",  "beside", "before the auction"),
 ("The owner asked",         "dog",        "crate",    "pawed",     "paw",     "eagerly",     "Maya",  "beside", "during the thunderstorm"),
 ("The farmer wondered",     "goat",       "wagon",    "butted",    "butt",    "stubbornly",  "Beth",  "behind", "before breakfast"),
 ("The teacher asked",       "monkey",     "branch",   "clawed",    "claw",    "madly",    "Ella",  "beside", "during the field trip"),
 ("The lifeguard wondered",  "swimmer",    "rail",     "kicked",    "kick",    "desperately", "Kate",  "beside", "after the wave hit"),
 ("The roofer asked",        "apprentice", "ladder",   "hammered",  "hammer",  "angrily",     "Phil",  "beside", "before the lunch break"),
 ("The janitor wondered",    "student",    "desk",     "poked",     "poke",    "idly",        "Zoe",   "beside", "during the lecture"),
 ("The umpire asked",        "pitcher",    "bench",    "kicked",    "kick",    "furiously",   "Jorge", "beside", "after the ejection"),
 ("The bouncer wondered",    "brawler",    "bar",      "punched",   "punch",   "drunkenly",   "Vince", "beside", "before the cops came"),
 ("The producer asked",      "comedian",   "podium",   "slapped",   "slap",    "playfully",   "Dana",  "beside", "during the sketch"),
 ("The zookeeper wondered",  "gorilla",    "platform", "grabbed",   "grab",    "suddenly",    "Tim",   "beside", "before the feeding"),
 ("The trainer asked",       "lion",       "boulder",  "swiped",    "swipe",   "lazily",      "Chris", "beside", "during the show"),
 ("The host wondered",       "toddler",    "table",    "jabbed",    "jab",     "gleefully",   "Noah",  "beside", "during dessert"),
 ("The scoutmaster asked",   "camper",     "tent",     "whacked",   "whack",   "clumsily",    "Leo",   "beside", "before sunrise"),
 ("The chef wondered",       "dishwasher", "sink",     "smacked",   "smack",   "angrily",     "Omar",  "beside", "after the shift ended"),
]
assert len(FRAMES) == 36

CONDS = ["wh_at", "wh_loc", "wh_do", "wheth_at", "wheth_loc", "wheth_do"]

def build(frame, cond):
    matrix, agent, filler, V, Vb, adv, name, locP, tail = frame
    A = f"the {agent}"
    filler_type = "wh" if cond.startswith("wh_") else "whether"
    cont = cond.split("_")[1]
    # pre-critical material
    if filler_type == "wh":
        head = f"{matrix} which {filler} {A}"
    else:
        head = f"{matrix} whether {A}"
    if cont == "at":
        vp = f"{V} {adv} at {name}"
        P = "at"
    elif cont == "loc":
        vp = f"{V} {adv} {locP} {name}"
        P = locP
    else:
        vp = f"{adv} {V} {name}"
        P = ""
    if filler_type == "wh":
        post = f"from {tail}."
    else:
        post = f"from the {filler} {tail}."
    s = f"{head} {vp} {post}"
    words = s.split()
    # region indices (1-based word positions) for analysis
    idx_name = words.index(name) + 1
    idx_from = idx_name + 1
    idx_reveal = idx_from + 1          # 'before/during/...' in wh; 'the' in whether
    idx_P = idx_name - 1               # 'at' / locP / verb (in DO condition)
    regions = {
        "pos_P": idx_P, "pos_name": idx_name, "pos_from": idx_from, "pos_reveal": idx_reveal,
        "w_P": words[idx_P-1], "w_name": name, "w_from": "from", "w_reveal": words[idx_reveal-1],
    }
    # Hand-vetted distractors for the four critical positions (G-maze style);
    # every other position is left to A-maze ("AMAZE"). These are suggestions
    # chosen to be category-incompatible with the left context; review them.
    crit_distractors = {
        idx_P:      "chair",      # after Adv (at/loc) or after Adv before V (do): bare count noun is bad
        idx_name:   "slept" if cont != "do" else "slept",                # after P/V: finite verb is bad
        idx_from:   "cautious",                                          # after a name: bare adjective is bad
        idx_reveal: "went",                                              # after 'from': finite verb is bad
    }
    distractors = []
    for i, w in enumerate(words, start=1):
        if i == 1:
            distractors.append("x-x")
        elif i in crit_distractors:
            distractors.append(crit_distractors[i])
        else:
            distractors.append("AMAZE")
    # comprehension probes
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
    w.writerow(["item", "matrix", "agent", "filler", "verb_past", "verb_base", "adverb", "name", "locP", "tail"])
    for i, fr in enumerate(FRAMES, 1):
        w.writerow([i, *fr])

# write long items
rows = []
for i, fr in enumerate(FRAMES, 1):
    for c in CONDS:
        d = build(fr, c)
        d.update(item=i, condition=c, verb=fr[4])
        rows.append(d)
cols = ["item", "condition", "filler_type", "continuation", "verb", "P", "sentence", "n_words", "distractors",
        "pos_P", "pos_name", "pos_from", "pos_reveal", "w_P", "w_name", "w_from", "w_reveal",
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
# F1 whether + no gap (18); F2 wh with early DO gap (18); F3 wh adjunct/P-object (12);
# F4 declaratives with conative / intransitive V + PP (12); F5 relatives & misc (12)
FILLERS = [
 # ---- F1: whether, no gap (18)
 ("F1", "The manager asked whether the intern had finished the report before the meeting.", "Did the intern have a report to finish?", "Yes"),
 ("F1", "The pilot wondered whether the storm would reach the coast by evening.", "Was the pilot wondering about a storm?", "Yes"),
 ("F1", "The dentist asked whether the patient had been flossing every night.", "Did the dentist ask about brushing?", "No"),
 ("F1", "The librarian wondered whether the students would return the books on time.", "Was the librarian worried about overdue books?", "Yes"),
 ("F1", "The mechanic asked whether the brakes had squealed on the highway.", "Did the mechanic ask about the headlights?", "No"),
 ("F1", "The gardener wondered whether the frost had killed the tomatoes overnight.", "Was the gardener thinking about tomatoes?", "Yes"),
 ("F1", "The detective asked whether the witness had noticed a blue van.", "Did the detective ask about a red truck?", "No"),
 ("F1", "The conductor wondered whether the cellist would arrive before the rehearsal.", "Was the cellist already at the rehearsal?", "No"),
 ("F1", "The tailor asked whether the customer wanted cuffs on the trousers.", "Did the tailor ask about trousers?", "Yes"),
 ("F1", "The ranger wondered whether the hikers had packed enough water.", "Was the ranger concerned about water?", "Yes"),
 ("F1", "The professor asked whether the lab had ordered new microscopes.", "Did the professor ask about telescopes?", "No"),
 ("F1", "The baker wondered whether the oven had cooled down enough to clean.", "Was the baker planning to clean the oven?", "Yes"),
 ("F1", "The coach asked whether the goalie had iced her knee after practice.", "Did the coach ask about the goalie's elbow?", "No"),
 ("F1", "The realtor wondered whether the buyers had seen the leak in the basement.", "Was there a leak in the attic?", "No"),
 ("F1", "The waiter asked whether the couple wanted dessert with their coffee.", "Did the waiter offer dessert?", "Yes"),
 ("F1", "The sailor wondered whether the tide would turn before midnight.", "Was the sailor thinking about the tide?", "Yes"),
 ("F1", "The nurse asked whether the child had eaten anything since breakfast.", "Did the nurse ask about dinner plans?", "No"),
 ("F1", "The editor wondered whether the columnist would meet the Friday deadline.", "Was the deadline on Friday?", "Yes"),
 # ---- F2: wh with early direct-object gap (18)
 ("F2", "The manager asked which report the intern had finished before the meeting.", "Did the intern finish a report?", "Yes"),
 ("F2", "The pilot wondered which runway the tower had cleared for landing.", "Was the pilot thinking about a runway?", "Yes"),
 ("F2", "The dentist asked which tooth the patient had chipped on the popcorn.", "Did the patient chip a tooth on candy?", "No"),
 ("F2", "The librarian wondered which novel the students had chosen for the summer.", "Did the students choose a novel?", "Yes"),
 ("F2", "The mechanic asked which tire the driver had replaced last spring.", "Did the driver replace a tire?", "Yes"),
 ("F2", "The gardener wondered which seeds the neighbor had planted along the fence.", "Did the neighbor plant seeds along a wall?", "No"),
 ("F2", "The detective asked which window the burglar had forced open that night.", "Did the burglar force a door?", "No"),
 ("F2", "The conductor wondered which sonata the pianist would perform at the gala.", "Was the pianist performing at a gala?", "Yes"),
 ("F2", "The tailor asked which fabric the bride had picked for the lining.", "Did the bride pick a fabric?", "Yes"),
 ("F2", "The ranger wondered which trail the scouts had taken to the summit.", "Did the scouts take a trail to a lake?", "No"),
 ("F2", "The professor asked which article the committee had rejected without review.", "Did the committee reject an article?", "Yes"),
 ("F2", "The baker wondered which cake the customer had ordered for the wedding.", "Was the cake for a birthday?", "No"),
 ("F2", "The coach asked which drill the team had skipped during practice.", "Did the team skip a drill?", "Yes"),
 ("F2", "The realtor wondered which house the couple had toured on Sunday.", "Did the couple tour a house on Sunday?", "Yes"),
 ("F2", "The waiter asked which wine the critic had praised in the review.", "Did the critic praise a dessert?", "No"),
 ("F2", "The sailor wondered which rope the deckhand had coiled on the bow.", "Did the deckhand coil a rope?", "Yes"),
 ("F2", "The nurse asked which pill the child had swallowed by accident.", "Did the child swallow a coin?", "No"),
 ("F2", "The editor wondered which headline the columnist had rewritten overnight.", "Did the columnist rewrite a headline?", "Yes"),
 # ---- F3: wh adjunct or P-object gap, no DO gap available early (12)
 ("F3", "The manager asked where the intern had left the signed contract.", "Did the manager ask about a contract?", "Yes"),
 ("F3", "The pilot wondered when the fog would finally lift from the valley.", "Was the pilot wondering about fog?", "Yes"),
 ("F3", "The dentist asked why the patient had canceled twice in one month.", "Did the patient cancel once?", "No"),
 ("F3", "The librarian wondered how the toddler had reached the top shelf.", "Was the librarian wondering about a toddler?", "Yes"),
 ("F3", "The mechanic asked which garage the truck had been towed to after the crash.", "Was the truck towed after a crash?", "Yes"),
 ("F3", "The gardener wondered which pot the fern had been growing in all winter.", "Was the fern growing in a pot?", "Yes"),
 ("F3", "The detective asked which alley the suspect had slipped into after the robbery.", "Did the suspect slip into a shop?", "No"),
 ("F3", "The conductor wondered where the violas had been seated during the recording.", "Did the conductor wonder about the cellos?", "No"),
 ("F3", "The tailor asked which drawer the buttons had been stored in since June.", "Were the buttons stored in a jar?", "No"),
 ("F3", "The ranger wondered which cabin the campers had stayed in over the weekend.", "Did the campers stay in a cabin?", "Yes"),
 ("F3", "The professor asked when the grant had been submitted to the agency.", "Did the professor ask about a grant?", "Yes"),
 ("F3", "The baker wondered which shelf the yeast had been sitting on all week.", "Had the yeast been in the freezer?", "No"),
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
    for i, (matrix, agent, filler, V, Vb, adv, name, locP, tail) in enumerate(FRAMES, 1):
        A = f"The {agent}"
        w.writerow([i, "P1_DO_at",     f"{A} {V} the {filler} at {name}.",          "<= 3.0", "positional parse of wh_at must be implausible (rescue blocked)"])
        w.writerow([i, "P2_DO_loc",    f"{A} {V} the {filler} {locP} {name}.",      ">= 4.5", "positional parse of wh_loc must be plausible (control is a true baseline)"])
        w.writerow([i, "P3_conative",  f"{A} {V} at {name}.",                       ">= 5.0", "conative frame with animate target is natural"])
        w.writerow([i, "P4_DO_name",   f"{A} {V} {name}.",                          ">= 5.0", "DO control with animate object is natural"])
        w.writerow([i, "P5_DO_filler", f"{A} {V} the {filler}.",                    ">= 4.5", "filler is a plausible object: parser should keep the DO gap"])
        w.writerow([i, "P6_final_at",  f"{A} {V} at {name} from the {filler}.",     ">= 5.0", "intended final interpretation of wh_at / wheth_at"])
        w.writerow([i, "P7_final_do",  f"{A} {V} {name} from the {filler}.",        ">= 5.0", "intended final interpretation of wh_do / wheth_do"])
        w.writerow([i, "P8_final_loc", f"{A} {V} {locP} {name} from the {filler}.", ">= 4.0", "object-deletion reading needed for wh_loc / wheth_loc"])

with open(os.path.join(OUT, "norming_instrument.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "question", "criterion"])
    for i, (matrix, agent, filler, V, Vb, adv, name, locP, tail) in enumerate(FRAMES, 1):
        w.writerow([i, f"How easily could someone {Vb} something with a {filler}?", "<= 2.5 (blocks the instrument/directional rescue: '{V} the {filler} at {name}' = aim the filler)"])

with open(os.path.join(OUT, "norming_acceptability.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["item", "condition", "sentence", "criterion"])
    for r in rows:
        w.writerow([r["item"], r["condition"], r["sentence"], ">= 4.0 mean; no condition more than 1.0 below its own filler_type mean"])

verbs = sorted({fr[4] for fr in FRAMES})
with open(os.path.join(OUT, "norming_verbs.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["verb_base", "n_items", "corpus_V_NP", "corpus_V_at_NP", "conative_bias", "elicited_at_rate", "note"])
    for v in verbs:
        n = sum(1 for fr in FRAMES if fr[4] == v)
        w.writerow([v, n, "", "", "", "", "fill corpus_* from COCA (V + NP vs V + at + NP, same sense); conative_bias = at/(at+NP); elicited_at_rate from completion task"])

print("items:", len(rows), "fillers:", len(FILLERS), "verbs:", len(verbs), "yes-probes in fillers:", yes)
for c in CONDS:
    print(c, "->", next(r["sentence"] for r in rows if r["condition"] == c and r["item"] == 1))
