# Analysis template: Conative x AFS Maze experiment (PCIbex results -> models)
# Preregistration-ready. Regions: P (at/beside/verb), NAME (critical), FROM, REVEAL.
suppressPackageStartupMessages({
  library(tidyverse); library(brms); library(lme4); library(lmerTest)
})

# --- 1. Read PCIbex results ---------------------------------------------------
# Expect a tidy CSV produced by a PCIbex read.pcibex()-style parser with columns:
# subj, list, item, condition, word_index, word, rt, correct, trial_type, probe_correct
d <- read_csv("results_tidy.csv", show_col_types = FALSE)
items <- read_csv("../materials/out/items_long.csv", show_col_types = FALSE)

d <- d |>
  filter(trial_type == "critical") |>
  left_join(items |> select(item, condition, filler_type, continuation, verb,
                            pos_P, pos_name, pos_from, pos_reveal),
            by = c("item", "condition")) |>
  mutate(region = case_when(word_index == pos_P ~ "P",
                            word_index == pos_name ~ "NAME",
                            word_index == pos_from ~ "FROM",
                            word_index == pos_reveal ~ "REVEAL",
                            TRUE ~ NA_character_))

# --- 2. Exclusions ------------------------------------------------------------
# Participants: overall Maze accuracy < 80% (all trials) or filler-probe accuracy < 75% -> drop.
# Trials: analyze decision times only for correct selections; drop the word after an
# error (post-error slowing) if the Maze was run in continue-after-error mode.
# RTs: < 150 ms or > 5000 ms removed; then log-transform.
raw <- read_csv("results_tidy.csv", show_col_types = FALSE)          # all trials, all words
maze_acc  <- raw |> group_by(subj) |> summarise(maze_acc = mean(correct), .groups = "drop")
probe_acc <- raw |> filter(trial_type == "filler") |> distinct(subj, item, probe_correct) |>
  group_by(subj) |> summarise(probe_acc = mean(probe_correct), .groups = "drop")
keep_subj <- inner_join(maze_acc, probe_acc, by = "subj") |>
  filter(maze_acc >= .80, probe_acc >= .75) |> pull(subj)
message(length(keep_subj), " participants retained of ", n_distinct(raw$subj))

d_all <- d |> filter(subj %in% keep_subj)        # retained participants, ALL selections (for error models, §7)
d <- d_all |>
  group_by(subj, item) |> arrange(word_index, .by_group = TRUE) |>
  mutate(prev_err = lag(correct, default = TRUE) == FALSE) |> ungroup() |>
  filter(correct, !prev_err, rt > 150, rt < 5000) |>
  mutate(logrt = log(rt))                          # correct selections only (for RT models)

# --- 3. Contrasts -------------------------------------------------------------
# Relativizer: that = +.5, where = -.5 (column filler_type holds "that"/"where")
# Continuation (3 levels, loc as reference): C_at (at vs loc), C_do (do vs loc)
d <- d |> mutate(F = ifelse(filler_type == "that", .5, -.5),
                 C_at = ifelse(continuation == "at", 2/3, -1/3),
                 C_do = ifelse(continuation == "do", 2/3, -1/3))

# --- 4. Primary model: NAME region ------------------------------------------
# H_role (role linking): F:C_at > 0, comparable in sign to F:C_do
# H_pos  (position linking): F:C_at ~ 0 (or small, scaled by item plausibility P1)
m_name <- brm(logrt ~ F * (C_at + C_do) + (1 + F * (C_at + C_do) | subj) + (1 + F * (C_at + C_do) | item) + (1 | verb),
              data = filter(d, region == "NAME"),
              prior = c(prior(normal(0, 0.3), class = b), prior(normal(6.7, 1), class = Intercept),
                        prior(exponential(5), class = sd), prior(lkj(2), class = cor)),
              chains = 4, cores = 4, iter = 4000, warmup = 1000, seed = 2026)
print(summary(m_name))
# Report posterior P(F:C_at > 0), the ratio (F:C_at)/(F:C_do), and 95% CrI.

# --- 5. Time-course model: NAME vs REVEAL, full 2x3 (v2: where-baseline ends identically) ---
# Position linking: I_at ~ 0 at both regions; that_at ~ that_loc > that_do at REVEAL.
# Role linking: I_at > 0 at NAME and < 0 at REVEAL -> region x F x C_at interaction.
d_tc <- d |> filter(region %in% c("NAME", "REVEAL")) |>
  mutate(C_at = ifelse(continuation == "at", 2/3, -1/3),
         C_do = ifelse(continuation == "do", 2/3, -1/3))
m_tc <- brm(logrt ~ region * F * (C_at + C_do) + (1 + region * F * (C_at + C_do) | subj) + (1 | item) + (1 | verb),
                data = d_tc, prior = c(prior(normal(0, 0.3), class = b), prior(exponential(5), class = sd)),
                chains = 4, cores = 4, iter = 4000, warmup = 1000, seed = 2026)

# --- 6. Plausibility covariate (the position-linking rescue) ----------------------
# Join item-level norming (P1_DO_at - P2_DO_loc) and test whether F:C_at is moderated by it.
# Role linking predicts the interaction survives at P1 ~ P2; pure implausibility predicts it vanishes.
# norm <- read_csv("norming_results_item.csv"); d <- left_join(d, norm, by = "item")
# ... add + F:C_at:plaus_diff to the NAME model.

# --- 7. Maze errors as a DV --------------------------------------------------------
# Use d_all (NOT d, which is already filtered to correct selections).
d_err <- d_all |> mutate(F = ifelse(filler_type == "that", .5, -.5),
                         C_at = ifelse(continuation == "at", 2/3, -1/3),
                         C_do = ifelse(continuation == "do", 2/3, -1/3))
m_err_name <- glmer(correct ~ F * (C_at + C_do) + (1 + F | subj) + (1 | item),
                    data = filter(d_err, region == "NAME"), family = binomial)
m_err_reveal <- update(m_err_name, data = filter(d_err, region == "REVEAL"))

# --- 8. Interpretive probes ----------------------------------------------------------
# "Did the A V the FILLER?" (correct = No). Lingering positional parse -> more "Yes" in that_at / that_loc
# relative to where_*; compare that_at vs that_loc (role linking predicts fewer lingering errors in that_at).

# --- 9. Verb conative bias -------------------------------------------------------------
# Join norming_verbs.csv; test F:C_at:conative_bias. Role linking: effect grows with bias.
