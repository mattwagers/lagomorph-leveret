import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
regions = ["P\n(at/beside/V)", "NAME\n(Mark)", "FROM", "REVEAL\n(before)"]
x = np.arange(4)
# schematic wh-minus-whether differences (ms) at NAME; wh-only profile for FROM/REVEAL
prof = {
 "Position linking": {"wh_at": [10, 25, 20, 110], "wh_loc": [10, 0, 20, 110], "wh_do": [0, 120, 10, 30]},
 "Role linking":     {"wh_at": [10, 90, 10, 35],  "wh_loc": [10, 0, 20, 110], "wh_do": [0, 120, 10, 30]},
}
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6), sharey=True)
style = {"wh_at": ("#b3341f", "o", "that + at NAME (conative)"), "wh_loc": ("#2b6a9b", "s", "that + beside NAME (adjunct PP)"), "wh_do": ("#6b6b6b", "^", "that + NAME (filled DO)")}
for ax, (title, p) in zip(axes, prof.items()):
    for k, v in p.items():
        c, m, lab = style[k]
        ax.plot(x, v, marker=m, color=c, label=lab, lw=2)
    ax.set_xticks(x); ax.set_xticklabels(regions, fontsize=9); ax.set_title(title, fontsize=11)
    ax.axhline(0, color="k", lw=.5); ax.grid(alpha=.25)
axes[0].set_ylabel("Predicted disruption (ms)\nthat − where", fontsize=9)
axes[1].legend(fontsize=8, loc="upper left", frameon=False)
fig.suptitle("Schematic predictions: where the cost lands", fontsize=11)
fig.tight_layout(); fig.savefig("doc/fig/predictions.png", dpi=160)
print("ok")
