import csv, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gpt2_surprisal import word_surprisals
items = list(csv.DictReader(open(sys.argv[1], newline="")))
fillers = list(csv.DictReader(open(sys.argv[2], newline="")))
out = csv.writer(open(sys.argv[3], "w", newline=""))
out.writerow(["kind", "id", "condition", "position", "word", "surprisal", "n_pieces", "distractor", "distractor_surprisal"])
t0 = time.time()
seen = set()
for r in items:
    key = (r["item"], r["condition"])
    if key in seen: continue          # items_maze.csv lists each item x condition once per list; score once
    seen.add(key)
    words = r["sentence"].split(); dis = r["distractors"].split()
    for x in word_surprisals(words, dis):
        out.writerow(["item", r["item"], r["condition"], x["position"], x["word"], round(x["surprisal"], 3), x["n_pieces"], x["distractor"], None if x["distractor_surprisal"] is None else round(x["distractor_surprisal"], 3)])
    print(key, round(time.time() - t0), "s", flush=True)
for r in fillers:
    words = r["sentence"].split(); dis = r["distractors"].split()
    for x in word_surprisals(words, dis):
        out.writerow(["filler", r["filler_id"], r["family"], x["position"], x["word"], round(x["surprisal"], 3), x["n_pieces"], x["distractor"], None if x["distractor_surprisal"] is None else round(x["distractor_surprisal"], 3)])
print("done", round(time.time() - t0), "s")
