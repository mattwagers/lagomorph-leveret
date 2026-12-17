import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, sys, os
src, items_csv, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(outdir, exist_ok=True)
s = pd.read_csv(src)
it = pd.read_csv(items_csv).drop_duplicates(["item", "condition"])[["item", "condition", "pos_rel", "pos_name"]]
d = s[s.kind == "item"].copy(); d["id"] = d["id"].astype(int)
d = d.merge(it, left_on=["id", "condition"], right_on=["item", "condition"])
d["offset"] = d.position - d.pos_name          # 0 = NAME; -1 = P slot; +1 = FROM; +2 = REVEAL
d["margin"] = d.distractor_surprisal - d.surprisal
d["rel"] = d.condition.str.split("_").str[0]; d["cont"] = d.condition.str.split("_").str[1]

COL = {"that_at": "#2a78d6", "that_loc": "#eb6834", "that_do": "#1baf7a", "where_at": "#2a78d6", "where_loc": "#eb6834", "where_do": "#1baf7a"}
LS = {"that": "-", "where": "--"}
LAB = {"at": "at NAME (conative)", "loc": "beside NAME (adjunct)", "do": "NAME (filled DO)"}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#52514e", "grid.color": "#e6e5e1"})

# ---- Fig 1: word-by-word mean surprisal: left panel aligned on the relativizer, right on NAME ----------
d["off_rel"] = d.position - d.pos_rel
fig, (axL, axR) = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True, gridspec_kw={"width_ratios": [6, 5]})
gl = d.groupby(["condition", "rel", "cont", "off_rel"]).surprisal.agg(["mean", "sem", "count"]).reset_index()
gl = gl[(gl.off_rel >= -5) & (gl.off_rel <= 3) & (gl["count"] >= 30)]
for cond, gg in gl.groupby("condition"):
    rel, cont = cond.split("_")
    axL.plot(gg.off_rel, gg["mean"], ls=LS[rel], color=COL[cond], lw=2, marker="o", ms=4, label=f"{rel} + {LAB[cont]}")
    axL.fill_between(gg.off_rel, gg["mean"] - gg["sem"], gg["mean"] + gg["sem"], color=COL[cond], alpha=.08, lw=0)
tl = {-5: "The", -4: "SUBJ", -3: "V-matrix", -2: "the", -1: "HEAD", 0: "REL", 1: "the", 2: "AGENT", 3: "was"}
axL.set_xticks(list(tl)); axL.set_xticklabels(list(tl.values()))
axL.set_ylabel("GPT-2 surprisal of the real word (bits)"); axL.grid(axis="y", lw=.5); axL.set_title("aligned on the relativizer", fontsize=10)
g = d.groupby(["condition", "rel", "cont", "offset"]).surprisal.agg(["mean", "sem", "count"]).reset_index()
g = g[(g.offset >= -3) & (g.offset <= 3) & (g["count"] >= 30)]
for cond, gg in g.groupby("condition"):
    rel, cont = cond.split("_")
    axR.plot(gg.offset, gg["mean"], ls=LS[rel], color=COL[cond], lw=2, marker="o", ms=4, label=f"{rel} + {LAB[cont]}")
    axR.fill_between(gg.offset, gg["mean"] - gg["sem"], gg["mean"] + gg["sem"], color=COL[cond], alpha=.08, lw=0)
ticks = {-3: "V-ing | Adv", -2: "Adv | V-ing", -1: "P | V-ing", 0: "NAME", 1: "from", 2: "REVEAL", 3: "tail+1"}
axR.set_xticks(list(ticks)); axR.set_xticklabels(list(ticks.values()))
axR.axvspan(-1.5, 2.5, color="#f0efec", zorder=0); axR.grid(axis="y", lw=.5); axR.set_title("aligned on NAME (shaded = analysis regions)", fontsize=10)
axR.legend(ncol=1, frameon=False, fontsize=8, title="solid = that, dashed = where", title_fontsize=8, loc="upper right")
fig.suptitle("Word-by-word GPT-2 surprisal by condition (mean ± SE over 36 items)", fontsize=11)
fig.tight_layout(); fig.savefig(f"{outdir}/fig1_wbw_surprisal.png", dpi=160); plt.close(fig)

# ---- Fig 2: the design's contrasts in surprisal units ---------------------------------------------------
def cell(cont, rel, off):
    return d[(d.cont == cont) & (d.rel == rel) & (d.offset == off)].set_index("item").surprisal
rows = []
for off, name in [(-1, "P / V"), (0, "NAME"), (1, "from"), (2, "REVEAL")]:
    base = cell("loc", "that", off) - cell("loc", "where", off)
    for cont, lab in [("at", "I_at = (that−where)_at − (that−where)_loc"), ("do", "I_do = (that−where)_do − (that−where)_loc")]:
        c = (cell(cont, "that", off) - cell(cont, "where", off)) - base
        rows.append(dict(region=name, contrast=lab, mean=c.mean(), sem=c.sem(), n=len(c)))
    simple = cell("at", "that", off) - cell("loc", "that", off)
    rows.append(dict(region=name, contrast="that_at − that_loc (simple)", mean=simple.mean(), sem=simple.sem(), n=len(simple)))
R = pd.DataFrame(rows); R.to_csv(f"{outdir}/contrasts_surprisal.csv", index=False)
fig, ax = plt.subplots(figsize=(8, 3.6))
regs = ["P / V", "NAME", "from", "REVEAL"]; x = np.arange(len(regs)); w = .26
cols = {"I_at = (that−where)_at − (that−where)_loc": "#2a78d6", "I_do = (that−where)_do − (that−where)_loc": "#1baf7a", "that_at − that_loc (simple)": "#eb6834"}
for k, (lab, col) in enumerate(cols.items()):
    sub = R[R.contrast == lab].set_index("region").loc[regs]
    ax.bar(x + (k - 1) * w, sub["mean"], w, yerr=sub["sem"], color=col, label=lab, capsize=2, lw=0)
ax.axhline(0, color="#52514e", lw=.8); ax.set_xticks(x); ax.set_xticklabels(regs)
ax.set_ylabel("bits"); ax.legend(frameon=False, fontsize=8); ax.grid(axis="y", lw=.5)
ax.set_title("Design contrasts computed on GPT-2 surprisal (what an expectation-only account predicts)")
fig.tight_layout(); fig.savefig(f"{outdir}/fig2_contrasts.png", dpi=160); plt.close(fig)

# ---- Fig 3: distractor quality: margin by slot -----------------------------------------------------------
m = s.copy(); m["margin"] = m.distractor_surprisal - m.surprisal
m = m[m.distractor.notna() & (m.distractor != "x-x")]
crit = d[d.offset.between(-1, 2)][["id", "condition", "position"]].assign(critical=True)
m = m.merge(crit.rename(columns={"id": "id_"}).assign(id=lambda z: z.id_.astype(str)).drop(columns="id_"),
            left_on=["id", "condition", "position"], right_on=["id", "condition", "position"], how="left")
m["slot"] = np.where(m.kind == "filler", "filler", np.where(m.critical == True, "item: critical slot", "item: other slot"))
fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.3), sharey=True)
for ax, (slot, col) in zip(axes, [("item: critical slot", "#2a78d6"), ("item: other slot", "#eb6834"), ("filler", "#1baf7a")]):
    v = m[m.slot == slot].margin
    ax.hist(v, bins=np.arange(-10, 32, 1), color=col, lw=0)
    ax.axvline(0, color="#52514e", lw=.8); ax.axvline(3, color="#52514e", lw=.8, ls=":")
    ax.set_title(f"{slot}\nn={len(v)}, median {v.median():.1f} bits, <3 bits: {(v<3).mean()*100:.1f}%", fontsize=9)
    ax.set_xlabel("distractor − real word surprisal (bits)")
axes[0].set_ylabel("choices"); fig.suptitle("Distractor margin (positive = distractor less expected than the real word; dotted = 3-bit floor)", fontsize=10)
fig.tight_layout(); fig.savefig(f"{outdir}/fig3_margin.png", dpi=160); plt.close(fig)

# ---- Fig 4: margin by offset for items, per condition --------------------------------------------------
fig, ax = plt.subplots(figsize=(10, 3.8))
gm = d[d.distractor != "x-x"].groupby(["condition", "rel", "cont", "offset"]).margin.agg(["mean", "sem", "count"]).reset_index()
gm = gm[(gm.offset >= -3) & (gm.offset <= 3) & (gm["count"] >= 30)]
for cond, gg in gm.groupby("condition"):
    rel, cont = cond.split("_")
    ax.plot(gg.offset, gg["mean"], ls=LS[rel], color=COL[cond], lw=2, marker="o", ms=4, label=f"{rel} + {LAB[cont]}")
ax.set_xticks(list(ticks)); ax.set_xticklabels(list(ticks.values()))
ax.axhline(0, color="#52514e", lw=.8); ax.axvspan(-1.5, 2.5, color="#f0efec", zorder=0); ax.grid(axis="y", lw=.5)
ax.set_ylabel("margin (bits)"); ax.legend(ncol=2, frameon=False, fontsize=8)
ax.set_title("Distractor margin word by word (should be uniformly high; a dip = a distractor the LM finds plausible)")
fig.tight_layout(); fig.savefig(f"{outdir}/fig4_margin_wbw.png", dpi=160); plt.close(fig)

# ---- Tables ---------------------------------------------------------------------------------------------
worst = m.sort_values("margin").head(40)[["kind", "id", "condition", "position", "word", "distractor", "surprisal", "distractor_surprisal", "margin"]]
worst.to_csv(f"{outdir}/worst_margins.csv", index=False)
# per-item critical-region surprisal table
tab = d[d.offset.between(-1, 2)].pivot_table(index=["item", "condition"], columns="offset", values="surprisal").reset_index()
tab.columns = ["item", "condition", "P_or_V", "NAME", "from", "REVEAL"]; tab.to_csv(f"{outdir}/critical_surprisal_by_item.csv", index=False)
print(R.round(2).to_string(index=False))
print("\nworst margins:\n", worst.head(15).to_string(index=False))
