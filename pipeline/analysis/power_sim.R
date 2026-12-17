# Power simulation for the Conative x AFS Maze experiment
# 2 (Relativizer: that / where) x 3 (Continuation: at / loc / do), 36 items, Latin square.
# DV: log Maze decision time at the critical word (the animate name).
# Key test: Filler x (at vs loc) interaction. Fit with lme4; p from lmerTest (Satterthwaite).
# Companion: power_sim.py (faster, by-subject contrast approximation) produced power_results.csv.

suppressPackageStartupMessages({
  library(lme4); library(lmerTest); library(dplyr); library(purrr); library(tibble)
})

simulate_once <- function(N = 140, n_items = 36,
                          eff_at = 0.06,   # Filler x at interaction (log units; 0.06 ~ 50 ms at 800 ms)
                          eff_wh = 0.05,   # cost of carrying a wh-filler, all wh cells
                          eff_do = 0.15,   # DO filled-gap effect (positive control)
                          sd_subj = 0.22, sd_item = 0.06, sd_slope = 0.06, sd_res = 0.32,
                          loss = 0.15) {
  conds <- expand.grid(filler = c("that", "where"), cont = c("at", "loc", "do"),
                       stringsAsFactors = FALSE)
  conds$cond <- paste(conds$filler, conds$cont, sep = "_")
  subj <- tibble(subj = seq_len(N), s_int = rnorm(N, 0, sd_subj), s_slope = rnorm(N, 0, sd_slope),
                 list = ((seq_len(N) - 1) %% 6) + 1)
  item <- tibble(item = seq_len(n_items), i_int = rnorm(n_items, 0, sd_item))
  d <- tidyr::crossing(subj, item) |>
    mutate(cidx = ((item - 1 + list - 1) %% 6) + 1,
           cond = conds$cond[cidx], filler = conds$filler[cidx], cont = conds$cont[cidx],
           mu = log(800) + s_int + i_int +
                eff_wh * (filler == "that") +
                eff_do * (filler == "that" & cont == "do") +
                (eff_at + s_slope) * (filler == "that" & cont == "at"),
           logrt = rnorm(n(), mu, sd_res)) |>
    filter(runif(n()) > loss)
  # contrasts: Filler sum-coded; Continuation: at vs loc (key), do vs loc (positive control)
  d <- d |> mutate(F = ifelse(filler == "that", .5, -.5),
                   C_at = ifelse(cont == "at", 2/3, -1/3),
                   C_do = ifelse(cont == "do", 2/3, -1/3))
  m <- lmer(logrt ~ F * (C_at + C_do) + (1 + F:C_at | subj) + (1 | item), data = d,
            control = lmerControl(calc.derivs = FALSE))
  co <- summary(m)$coefficients
  c(p_at = co["F:C_at", "Pr(>|t|)"], p_do = co["F:C_do", "Pr(>|t|)"])
}

run_power <- function(N, eff_at, nsim = 200) {
  res <- map_dfr(seq_len(nsim), ~ as_tibble_row(simulate_once(N = N, eff_at = eff_at)))
  tibble(N = N, eff_at = eff_at, ms_approx = round(800 * (exp(eff_at) - 1)),
         power_at = mean(res$p_at < .05), power_do = mean(res$p_do < .05))
}

if (sys.nframe() == 0) {
  set.seed(2026)
  grid <- expand.grid(N = c(100, 120, 140, 160), eff_at = c(0.04, 0.06, 0.08, 0.10))
  out <- pmap_dfr(grid, run_power, nsim = 200)
  print(out)
  readr::write_csv(out, "power_results_lmer.csv")
}
