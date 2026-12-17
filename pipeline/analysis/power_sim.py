#!/usr/bin/env python3
"""Quick power simulation for the 2 (Relativizer: that/where) x 3 (Continuation: at/loc/do) Maze design.
Mirror of power_sim.R; used to populate the design document. Log-normal Maze decision times at the
critical word (name), crossed subject/item random intercepts, by-subject random slope on the key
interaction, 15% trial loss (errors / aborted trials). Test: by-subject interaction contrast
(at_wh - at_wheth) - (loc_wh - loc_wheth), one-sample t, alpha = .05 two-sided.
"""
import numpy as np, itertools, csv, os
rng = np.random.default_rng(7)

def simulate(N, n_items=36, eff_at=0.06, eff_wh=0.05, eff_do=0.15,
             sd_subj=0.22, sd_item=0.06, sd_slope=0.06, sd_res=0.32, loss=0.15):
    # cell effects on log scale, Filler x Continuation
    conds = [("that","at"),("that","loc"),("that","do"),("where","at"),("where","loc"),("where","do")]
    subj_int = rng.normal(0, sd_subj, N)
    subj_slope = rng.normal(0, sd_slope, N)           # individual size of the at-interaction
    item_int = rng.normal(0, sd_item, n_items)
    per_cell = n_items // 6
    cell_means = {c: [] for c in conds}
    for s in range(N):
        # Latin square: each subject sees per_cell items in each condition
        items = rng.permutation(n_items)
        for ci, c in enumerate(conds):
            its = items[ci*per_cell:(ci+1)*per_cell]
            f, k = c
            mu = np.log(800) + subj_int[s] + item_int[its]
            if f == "that":
                mu = mu + eff_wh
                if k == "do": mu = mu + eff_do
                if k == "at": mu = mu + eff_at + subj_slope[s]
            y = rng.normal(mu, sd_res)
            keep = rng.random(len(y)) > loss
            y = y[keep]
            cell_means[c].append(y.mean() if len(y) else np.nan)
    M = {c: np.array(v) for c, v in cell_means.items()}
    contrast = (M[("that","at")] - M[("where","at")]) - (M[("that","loc")] - M[("where","loc")])
    contrast = contrast[~np.isnan(contrast)]
    t = contrast.mean() / (contrast.std(ddof=1) / np.sqrt(len(contrast)))
    # DO positive control for reference
    do_c = (M[("that","do")] - M[("where","do")]) - (M[("that","loc")] - M[("where","loc")])
    t_do = do_c.mean() / (do_c.std(ddof=1) / np.sqrt(len(do_c)))
    return t, t_do

def power(N, eff, nsim=600):
    crit = 1.98
    hits = hits_do = 0
    for _ in range(nsim):
        t, t_do = simulate(N, eff_at=eff)
        hits += abs(t) > crit; hits_do += abs(t_do) > crit
    return hits / nsim, hits_do / nsim

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "power_results.csv")
    rows = []
    for N, eff in itertools.product([100, 120, 140, 160], [0.04, 0.06, 0.08, 0.10]):
        p, p_do = power(N, eff)
        ms = round(800 * (np.exp(eff) - 1))
        rows.append((N, eff, ms, round(p, 3), round(p_do, 3)))
        print(f"N={N:3d} at-interaction={eff:.2f} (~{ms} ms)  power={p:.2f}   DO-control power={p_do:.2f}")
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["N", "effect_log", "effect_ms_approx", "power_at_interaction", "power_do_control"])
        w.writerows(rows)
