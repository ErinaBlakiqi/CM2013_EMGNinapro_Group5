# Results log — `EMG_Ninapro`, `T5`

> **Copy this file into YOUR team's project repository** (not this scaffold repo) as
> `RESULTS.md`, and add one row per iteration as you go — not the night before the deadline.
> It exists because Chapter 16 §16.3 defines an iteration as *done* only when it (1) runs end
> to end to a result, (2) reports the primary metric **with its spread**, (3) is committed with
> a note saying what changed and why, and (4) is at least as good as the previous iteration —
> **or** says in writing why the change was kept anyway. This table is where (2), (3) and (4)
> land; `git log` is where (1) becomes checkable. It also makes writing the report an assembly
> job rather than an archaeology project.
>
> **This file is graded.** `CAPSTONE_REPORT_RUBRIC.md` **Criterion 9 — Iteration & revision
> history (3 pts)** takes `RESULTS.md` as its evidence, and it asks for one specific thing that
> a forward-only log cannot show: **at least one earlier decision you went back and changed
> because of a downstream result**, with the symptom that sent you back named. A row that
> *lowered* the headline metric and was kept for a stated reason is full-marks evidence, not a
> weakness. Rows here are also direct evidence for "Reproducibility & engineering" and "Report
> quality & defence".

**Track:** `emg_ninapro` ·
**Split unit:** `subject` for new-subject evaluation; `repetition` for within-subject evaluation ·
**Primary metric:** `macro-F1` ·
**Evaluation mode(s):** `within-subject + new-subject`

## Iteration log

Paste the metric straight from the harness — `rep["summary"]` prints the required shape, e.g.
`mean cohens_kappa 0.61 (sd 0.12, range 0.34-0.73 across 8 subjects)`. A pooled number with no
spread is half a result.

| # | Date | What changed & why (one line) | Primary metric **with spread** | Better than previous? | If not — why it was kept | Commit |
|---|---|---|---|---|---|---|
| 1 | 2026-10-05 | Supplied baseline, unchanged — establish the baseline on real Ninapro DB1 data | within-subject: mean macro-F1 0.788 (sd 0.054, range 0.741–0.881 across 5 subjects); new-subject: mean macro-F1 0.159 (sd 0.045, range 0.092–0.216 across 5 subjects) | — (baseline) | — | a0e08830cb71e1c6671cbfab15740ca0d2eaa7ca |
| 2 | 2026-11-06 | Tested fixed 3-sample causal moving-average smoothing on the preprocessed Ninapro DB1 EMG envelopes to assess whether reducing short-term fluctuations improves classification. Compared against the unchanged baseline using the same group-aware evaluation harness. | Within-subject: mean macro-F1 0.785 (sd 0.051, range 0.742–0.874 across 5 subjects); new-subject: mean macro-F1 0.172 (sd 0.046, range 0.096–0.219 across 5 subjects). Pooled macro-F1: within-subject 0.781; new-subject 0.205. | Mixed: pooled new-subject macro-F1 increased 0.191 → 0.205, but within-subject decreased 0.783 → 0.781. | Retained as an optional experimental configuration, not yet selected as the final default. The cross-subject improvement is small relative to between-subject variability; additional comparisons are needed before selecting the final preprocessing method. | 4471f14 |
| 3 | 2026-11-07 | Expanded the Ninapro DB1 E1 development cohort from S1–S5 to S1–S10 (27,575 windows) and reran the identity baseline to establish a reference for further preprocessing comparisons. Verified that official hold-out subjects S23–S27 were excluded. | Within-subject: mean macro-F1 0.802 (sd 0.045, range 0.742–0.883 across 10 subjects); new-subject: mean macro-F1 0.158 (sd 0.060, range 0.063–0.250 across 10 subjects). Pooled macro-F1: within 0.799; new 0.185. | Not directly comparable with previous iterations because the development cohort changed. | Retained as the expanded-cohort identity reference. The large within-subject/new-subject gap motivates further preprocessing investigations. | `f7aed8a`|
| 4 | 2026-11-07 | Investigated inter-subject and inter-channel EMG amplitude variation on Ninapro DB1 E1 (S1–S10). Implemented per-window RMS normalization using two approaches: P1 (`rms_per_channel`) and P2 (`rms_global`). Validated both on 27,575 real EMG windows and verified preservation of the existing preprocessing methods. | Not yet evaluated. P1 and P2 passed numerical and integration validation, but downstream classification macro-F1 (mean ± SD) is pending. | Not yet determined — no classification comparison performed. | Retained as optional, validated preprocessing candidates for controlled downstream evaluation. Identity preprocessing remains the reference; neither P1 nor P2 has been selected as the final method. | `17373b7` |
| 5 | 2026-11-13 | Tuned Random Forest hyperparameters on Ninapro DB1 E1, S1-S10, using new-subject LOSO evaluation. Tested min_samples_leaf, max_depth, and max_features one at a time while keeping preprocessing and feature extraction unchanged. | Original RF baseline: mean macro-F1 0.160 (sd 0.060, range 0.074-0.260 across 10 subjects). Best tuned RF: mean macro-F1 0.175 (sd 0.068, range 0.084-0.266 across 10 subjects). | No clear improvement. Mean increased by 0.015, but the difference was small relative to between-subject variability. | Tuned RF (min-samples_leaf=10, max_depth=10, max_features="log2") retained as a provisional candidate; final pipeline pending. Within-subject evaluation was pending at this stage. | 9560f57 |
| 6 | 2026-11-16 | Downstream classification of the registered P1 (`rms_per_channel`) and P2 (`rms_global`) normalizations vs the identity baseline on S1–S10, to test whether per-window amplitude normalization improves new-subject generalization. Only `preprocess` changed (50 baseline features, `select="none"`, default RF, seed 0, identical folds). | Baseline: within mean macro-F1 0.802 (sd 0.045, range 0.742–0.883); new-subject 0.158 (sd 0.060, range 0.063–0.250). P1: within 0.528 (sd 0.079, range 0.395–0.637); new 0.134 (sd 0.046, range 0.065–0.187). P2: within 0.806 (sd 0.046, range 0.744–0.880); new 0.147 (sd 0.058, range 0.054–0.260), across 10 subjects. | No. P1 worse in both modes (paired within −0.274, 0/10 subjects improved; new −0.024, 2/10 improved). P2: no measurable difference (within +0.004, 5/10; new −0.012, 4/10; both far below the across-subject SD). | Not kept. P1 falsified: per-channel window RMS removes the channel-amplitude information that discriminates gestures. P2 gave no measurable benefit, so the simpler identity baseline is retained. Neither method reduced the within/new-subject gap, which motivates per-subject calibration (P3). | f3bbbf6 |
| 7 | 2026-11-16 | Measured the noise floor: reran the unchanged baseline with seeds 0–4 on the same S1–S10 folds, so later differences can be judged against run-to-run variation (`experiment_seed_noise.py`). Pipeline unchanged. | Within-subject: subject-mean macro-F1 0.8016 (sd across seeds 0.0005, range 0.8009–0.8021); new-subject: 0.1586 (sd 0.0013, range 0.1566–0.1597), 10 subjects, 5 seeds. | n/a — measurement only, no pipeline change. | Seed variation is negligible (≤0.003); between-subject variation is the limiting uncertainty, so comparisons are judged by paired per-subject change and its SE (paired SD/√10). Under this rule P1's within-subject drop is clearly real and P2's changes are not measurable. | 8862b1e |
| 8 | 2026-11-16 | P3 per-subject calibration (`subject_calibration`): each channel divided by its RMS over the subject's calibration repetition (rep 1 of all gestures), targeting the between-subject amplitude scale found in the diagnostics. Plan and decision rule committed before evaluation. Rep 1 removed from training and scoring for BOTH configs (24,657 scored windows); only `preprocess` changed. | Baseline (reps 2–10): within mean macro-F1 0.812 (sd 0.041, range 0.759–0.875); new 0.158 (sd 0.063, range 0.073–0.262). P3: within 0.812 (sd 0.041, range 0.759–0.875); new 0.195 (sd 0.067, range 0.073–0.260), 10 subjects. | Yes, new-subject: paired +0.037 (SE 0.014, 2.6 SE), 8/10 subjects improved, pooled new-subject macro-F1 0.185→0.201, κ 0.118→0.138. Within-subject unchanged (+0.0001), as predicted. | Adopted as the preprocessing for the merged pipeline: meets the pre-registered rule. Cost: a calibration session per new user. Gap remains large (0.812 vs 0.195), and the worst subject (S7) was not helped. To be confirmed once on S11–S22. | a81f9df |
| 9 | 2026-11-17 | Spectrum check: Welch PSD of the continuous 10-channel E1 envelope of S1–S10 (`experiment_spectrum_check.py`, figure `spectrum_check.png`) to decide whether any denoising filter is justified. Pipeline unchanged. | n/a — no classification run. Median 89.4% of power below 2 Hz, ~98% below 10 Hz, 0.01% in 45–50 Hz; no peak at 50 Hz (ratio 0.92). | n/a — check only. | No filter added: no powerline or narrowband interference present. Only a small broad bump near 10–11 Hz (physiological tremor range), not filtered. | fbca3f1 |
| 10 | 2026-11-17 | Consistency rerun: 3-sample causal moving average (Iteration 2, previously S1–S5 only) vs identity on S1–S10 with the same setup as P1/P2 (27,575 windows, 50 baseline features, default RF, seed 0, identical folds), so all preprocessing configurations are compared on the same subjects. Not a new configuration. | Baseline: within mean macro-F1 0.802 (sd 0.045, range 0.742–0.883); new 0.158 (sd 0.060, range 0.063–0.250). Moving average: within 0.799 (sd 0.043, range 0.742–0.874); new 0.159 (sd 0.063, range 0.062–0.254), 10 subjects. | No measurable difference: paired within −0.002 (SE 0.0014, 5/10 improved); new +0.001 (SE 0.0016, 5/10 improved). | Not adopted. The pooled new-subject gain seen on S1–S5 (+0.014) did not hold on S1–S10 (pooled 0.185→0.187), showing that small gains on few subjects are unreliable. | 3ddb07c |
| 11 | 2026-11-20 | Evaluated LinearSVC and RBF-SVM as alternative classifiers to Random Forest on Ninapro DB1 E1, S1-S10, using new-subject LOSO evaluation. Both models used C=1.0, balanced class weighting and StandardScaler fitted inside each training fold, with unchanged EMG features and no additional preprocessing or feature selection. | Linear SVM: mean macro-F1 0.175 (sd 0.077, range 0.046-0.308 across 10 subjects). RBF-SVM: mean macro-F1 0.169 (sd 0.060, range 0.078-0.243 across 10 subjects). | No clear improvement. Linear SVM matched the rounded mean of tuned RF (0.175), while RBF-SVM scored slightly lower. Differences were small relative to between-subject variability. | Both SVM models retained as provisional candidates. Within-subject evaluation was pending at this stage, and final classifier selection remained open. | a09360b |
| 12 | 2026-11-30 | Completed within-subject evaluation of the original and tuned RF configurations from iteration 5 to investigate the trade-off between within-subject performance and new-subject generalisation. Used S1-S10, repetition-grouped five-fold cross-validation within each subject, and unchanged preprocessing, features and hyperparameters. | Original RF: mean macro-F1 0.802 (sd 0.045, range 0.741-0.881 across 10 subjects). Tuned RF: mean macro-F1 0.776 (sd 0.050, range 0.719-0.854 across 10 subjects). Mean paired difference: -0.0264. | No. Within-subject performance decreased for all 10 subjects. The new-subject mean from iteration 5 increased only slightly (+0.015). | Original RF retained as reference. Tuned RF remains a provisional candidate pending comparison with other classifiers. The generalisation gap decreased from 0.642 to 0.601, partly due to reduced within-subject performance. | 1efd34e |
| 13 | 2026-11-30 | Completed within-subject evaluation of LinearSVC and RBF-SVM from iteration 11 using S1-S10 and repetition-grouped five-fold cross-validation within each subject. Kept classifier settings, preprocessing and features unchanged. StandardScaler was fitted inside each training fold. | Linear SVM: mean macro-F1 0.774 (sd 0.046, range 0.710-0.846 across 10 subjects). RBF-SVM: mean macro-F1 0.755 (sd 0.043, range 0.689-0.821 across 10 subjects). | No improvement over original RF (0.802). RBF-SVM performed worse than Linear SVM for all 10 subjects, with a mean paired difference of -0.0189. | Linear SVM retained as a provisional candidate. RBF-SVM not advanced because it achieved lower mean macro-F1 in both evaluation modes than Linear SVM. Final classifier selection pending evaluation of the combined pipeline. | 1efd34e |
| 12 | 2026-11-24 | Integration of all three stages into one config-driven pipeline (`run_pipeline.py`, `configs/`; features/mnf/model settings in `emg_ninapro.py`) and regression checks: each earlier experiment re-run through the merged code on S1–S10. | Baseline (r1) within 0.802 / new 0.158 and P3 (m0, reps 2–10) within 0.812 / new 0.195: identical to rows 3 and 8. IQR (r2) 0.798 / 0.159; relative RMS (r3) 0.815 / 0.162; tuned RF (r4) 0.775 / 0.174; RBF SVM (r5) 0.755 / 0.169 (identical to row 11); linear SVM (r6) 0.774 / 0.173. New-subject numbers: no calibration, except P3 (calibration). | n/a — integration check, no pipeline change. | Ports confirmed faithful: IQR and relative RMS features bit-identical to the original scripts; gains over each run's own baseline reproduced (relative RMS within +0.013; tuned RF new +0.016). Remaining differences of ≤0.002 in Random-Forest runs come from the order of training rows (the original runs loaded subjects in a different order); the order-independent RBF SVM matches exactly. First within-subject numbers for the alternative models: tuned RF 0.775, RBF SVM 0.755, linear SVM 0.774, all below the default RF (0.802). | to fill in |

*"Better" means better under the same honest harness — same split unit, same evaluation mode,
same seed. A change that lowers the metric can still be the right call (simpler, faster, more
robust across subjects, removes a leak). Say so in the column instead of quietly reverting it:
"kept — κ fell 0.02 but the worst-subject κ rose from 0.18 to 0.31" is a stronger result than a
silent higher mean.*

## Feature experiments — Iteration 2

The following feature experiments were carried out as part of Iteration 2 and verified
on 2026-11-07 using Ninapro DB1 Exercise E1, S1–S5 (13,875 windows). Compared against
the unchanged 50-feature baseline using the same Random Forest and group-aware
evaluation harness, with `preprocess="none"`, `select="none"` and `seed=0`.
Within-subject evaluation grouped by repetition; new-subject evaluation used
leave-one-subject-out.

| Experiment | Features | Within-subject mean macro-F1 (SD) | New-subject mean macro-F1 (SD) | Decision |
|---|---:|---:|---:|---|
| Baseline verification | 50 | 0.790 (0.054) | 0.161 (0.043) | Retained as the reference for these feature comparisons. Earlier baseline results are preserved. |
| RMS ablation | 40 | 0.779 (0.052) | 0.162 (0.039) | RMS retained in the baseline. Removing it reduced within-subject performance without a clear new-subject benefit. |
| Adding IQR | 60 | 0.783 (0.051) | 0.165 (0.043) | Retained as an experimental candidate, not yet selected as the final default. The small new-subject gain was inconsistent across subjects; its interaction with preprocessing has not been tested. |

Mean and SD are reported across five subjects. Pooled MAV–RMS correlations ranged
from 0.999392 to 0.999916. Adding IQR improved three of five test subjects, with a
mean paired macro-F1 change of +0.00445.

### S1–S10 rerun

On 2026-11-15, repeated the three feature configurations on Ninapro DB1 E1
(S1–S10, 27,575 windows) using the same Random Forest and evaluation settings.

| Experiment | Features | Within-subject mean macro-F1 (SD) | New-subject mean macro-F1 (SD) | Decision |
|---|---:|---:|---:|---|
| Baseline verification | 50 | 0.803 (0.044) | 0.158 (0.060) | Retained as the reference for these feature comparisons. |
| RMS ablation | 40 | 0.794 (0.044) | 0.158 (0.057) | RMS retained after within-subject performance decreased and new-subject mean macro-F1 stayed at 0.158. |
| Adding IQR | 60 | 0.799 (0.043) | 0.158 (0.059) | Kept as an experimental option. New-subject scores improved for four of ten subjects. |

See [FEATURE_EXPERIMENTS.md](FEATURE_EXPERIMENTS.md#s1s10-rerun) for pooled scores,
per-subject spread and run details.


#### Relative RMS on S1–S10

Replaced the ten regular RMS columns with per-window channel shares. Within-subject mean macro-F1 (SD, range) was 0.816 (0.042, 0.753–0.888) and new-subject mean macro-F1 was 0.164 (0.054, 0.091–0.260). New-subject macro-F1 increased for 9 subjects and decreased for 1 (mean paired change +0.00547). See [FEATURE_EXPERIMENTS.md](FEATURE_EXPERIMENTS.md#relative-rms-on-s1s10) for the paired comparison.

Code and verification log: `46a398b`; commit-reference update: `e6a0690`;
original experiments: `32acf7f`; baseline pipeline: `0741891`.
Detailed methods, pooled metrics, per-subject results and assistance disclosure are
recorded in [FEATURE_EXPERIMENTS.md](FEATURE_EXPERIMENTS.md).



## Leakage demonstration — Iteration 1

Using the real Ninapro DB1 data, the required one-time leakage demonstration gave:

| Split | Macro-F1 |
|---|---:|
| Naive random-window split (leaky) | 0.843 |
| Honest new-subject split | 0.191 |

The random-window split produced a much higher score because windows from the same subjects/repetitions can appear on both sides of the split. The honest new-subject evaluation is therefore the relevant deployment result for cross-subject generalisation.

## ⚠️ Before you fill in many rows — the garden of forking paths

The harness guarantees that **no single run** leaks a subject. It cannot guarantee anything
about the *sequence* of runs. Every row in the table above is scored on the **same**
group-aware folds, and those are the same folds that produce the number you will report. Try
twelve configurations against one held-out set and report the best, and the winner was chosen
partly because it happens to suit *these particular subjects*. Its margin over the runner-up is
optimistically biased, and nothing in the report will look wrong. This is a **selection effect**,
not a leak — which is exactly why the leakage guard cannot catch it, and why it has to be
handled by how you *plan* the work rather than by the code.

It bites hardest here because the cohorts are small: a dozen comparisons on five or six subjects
is a great deal of selection pressure on very little data.

Two defensible ways to handle it. **Say in the report which one you used** — Criterion 7 grades
the quality of the comparison, and this is part of that quality:

| approach | what you do | what it costs |
|---|---|---|
| **an explicit development set** | hold out a few groups *up front* as a DEV set; compare every design option on DEV only; run the chosen pipeline **once** on the untouched evaluation folds and report that | fewer groups serving each purpose — painful on these cohorts — and a noisier DEV estimate |
| **a comparison budget** | decide in advance how many configurations you will compare (a handful, not a sweep), write them into this file **before** you run them, and report the count | you may miss a better option, and you have to resist re-opening the budget once you have seen the numbers — which is the whole discipline |

Either way, two habits that cost nothing:

- **Record the count.** "We compared 6 configurations" belongs in the report. A team that
  compares six and says so is doing better science than one that compares twenty and shows a
  longer table.
- **Read a small margin as no margin.** If the difference between two options is smaller than
  the spread across your subjects/folds, it is not a result. Say "no measurable difference; we
  kept the simpler one" — that sentence earns marks, and claiming the 0.01 does not.

**Related, and equally invisible: *where* your preprocessing is fitted.** The notebook builds
features for every recording **before** `evaluate()` cuts the folds. That is safe for everything
the scaffold ships, because all of it is **stateless** — a fixed filter, or a threshold estimated
from one epoch's own samples. It stops being safe the moment you add a stage that **learns**:
CSP, PCA/ICA, a cohort-wide z-score, a learned artifact template. Fit one of those over all the
recordings and every held-out subject has already shaped the transform that built the training
features — and `assert_no_subject_leak` will still pass, because it checks group ids and cannot
see what a filter was learned from. A learned stage must be fitted **inside** the fold: as a step
in the classifier pipeline (cloned and refit per fold) or via `select_features()`. If you added
one, record here which of the two you used.

## Decision log — the choices behind the numbers

Rows above say *what happened*; this says *what you chose and why*, which is what §16.4 asks you
to make traceable and what the report's defence is built from. There is no single correct
pipeline here — the scaffold deliberately ships options, not answers. One line per decision;
add rows as the pipeline grows, and note the alternative you rejected.

| Pipeline module | Option chosen | Alternative(s) considered | Why this one (one sentence) | Iteration | Revised later? |
|---|---|---|---|---|---|
| 1. Data loading | Real Ninapro DB1, exercise E1, 5 subjects | Synthetic smoke data | Real data was used to establish the actual baseline required for the EMG track | 1 | — |
| 1. Data loading | Ninapro DB1, exercise E1, expanded from S1–S5 to S1–S10; official hold-out S23–S27 excluded | Synthetic smoke data; original five-subject cohort | Expanded the development cohort to obtain a more informative assessment of inter-subject variability while preserving the official hold-out. All 27,575 windows loaded successfully and the hold-out exclusion check passed. | 1, 3 | Yes — expanded the development cohort in Iteration 3; original baseline results preserved |
| 2. Preprocessing | Identity preprocessing (`preprocess="none"`) retained as baseline; fixed 3-sample causal moving average (`preprocess="moving_average"`) implemented as an optional configuration | No additional smoothing; subject-specific normalization (not yet implemented or evaluated) | Ninapro DB1 already contains rectified, low-pass-filtered EMG envelopes. A fixed causal moving average was tested to reduce short-term fluctuations without fitting parameters across subjects or accessing future samples. Results showed a small pooled new-subject improvement but no convincing overall benefit. | 2 | Not yet — final preprocessing selection pending |
| 2. Preprocessing | Identity (`none`) retained as the reference; `moving_average`, `rms_per_channel` (P1), and `rms_global` (P2) available as optional configurations | Fixed causal smoothing; per-window channel-wise RMS normalization; per-window global RMS normalization | Amplitude diagnostics motivated P1/P2. Both passed correctness and real-data validation, but downstream classification performance has not yet been compared. No final preprocessing method selected. | 2–4 | Yes — added P1/P2 following amplitude diagnostics; final selection pending |
| 2. Preprocessing | Identity (`none`) retained as the reference; P1 rejected; P2 not adopted | P1 per-channel window RMS; P2 global window RMS; 3-sample causal moving average | P1 lowered within-subject macro-F1 by 0.274 (0/10 subjects improved) and did not help new subjects; P2 and moving average changed scores by much less than the across-subject SD, so the simpler identity baseline was kept. | 6 | Yes — P1/P2 were added after the amplitude diagnostics, then rejected on downstream results; per-subject calibration (P3) planned next |
| 2. Preprocessing | P3 per-subject calibration (`subject_calibration`) adopted | Identity; moving average; P1 per-channel window RMS; P2 global window RMS | Only configuration with a measurable new-subject gain (+0.037, 2.6 SE, 8/10 subjects) under the pre-registered rule; within-subject unchanged; requires a named calibration procedure (one repetition of each gesture). | 8 | Yes — identity was the reference through iteration 7; per-window normalization (P1/P2) failed to reduce the gap, which led to subject-level calibration |
| 2. Preprocessing — denoising | No denoising filter applied | Powerline notch at 50 Hz; band-pass / additional low-pass filtering | Welch PSD of the continuous envelope (S1–S10) showed no powerline peak (49–50 Hz vs 40–48 Hz ratio median 0.92), about 98% of power below 10 Hz and only 0.01% in 45–50 Hz, so there was no noise to remove; extra low-pass smoothing (3-sample moving average) had already shown no measurable benefit. | 9 | — |
| 3. Feature extraction | Original 50-feature reference retained, including RMS; ten appended IQR features retained as an experimental candidate | Removing RMS (40 features); adding IQR (60 features) | RMS removal reduced within-subject performance without a clear new-subject benefit; IQR gave a small, inconsistent new-subject gain and has not been tested with the team's preprocessing. | 2 | No final default change — combined preprocessing/feature choice pending |
| 4. Feature selection | *e.g.* `select="none"` | ANOVA `SelectKBest`, tree importances | 14 features vs. ~1 800 epochs — pruning risked more than it saved | 1 | *e.g.* **yes, iter 4** — `select_k=20` was a no-op (harness said so); switched to `k=6` |
| 5. Classification, incl. `imbalance` | Tuned Random Forest retained as a provisional candidate: `n_estimators=200`, `min_samples_leaf=10`, `max_depth=10`, `max_features="log2"`, `class_weight="balanced"` | Original RF baseline; alternative values for `min_samples_leaf`, `max_depth` and `max_features` | Tuned RF increased mean new-subject macro-F1 from 0.160 to 0.175, but the improvement was small relative to between-subject variability. | 5 | Yes — within-subject evaluation in iteration 12 revealed a performance decrease from 0.802 to 0.776 across all 10 subjects. |
| 5. Classification, incl. `imbalance` | LinearSVC and RBF-SVM retained as provisional alternatives, both with `C=1.0`, `StandardScaler` and `class_weight="balanced"` | Original RF; tuned RF; linear versus non-linear SVM | Linear SVM matched the rounded new-subject mean macro-F1 of tuned RF (0.175), while RBF-SVM achieved 0.169. No clear improvement was established. | 11 | Yes — both SVM models were evaluated in within-subject mode in iteration 13. |
| 5. Classification, incl. `imbalance` | Original RF retained as reference; tuned RF and LinearSVC retained as provisional candidates; RBF-SVM not advanced | Original RF; tuned RF; LinearSVC; RBF-SVM | Original RF achieved the highest within-subject macro-F1 (0.802), while tuned RF and LinearSVC achieved the highest rounded new-subject mean (0.175). RBF-SVM performed worse than LinearSVC in both modes and reduced within-subject macro-F1 for all 10 subjects. | 12–13 | Final classifier selection pending evaluation of the combined pipeline. |
| 6. Inference |  |  |  |  |  |
| 7. Reporting |  |  |  |  |  |


## Our approach to selection effects

**Development set:** Ninapro DB1 E1 subjects S1–S10 are the development set.
All design comparisons (preprocessing, features, classifier settings) are made
on S1–S10 only, using the same within-subject (repetition-grouped) and
new-subject (subject-grouped) folds.

**Confirmation set:** training subjects S11–S22 are reserved and are not used
for any design decision. Once the final pipeline is chosen, it and the
supplied baseline are run **once** on S11–S22 and on all 22 training subjects,
and those results are reported as the final cross-validated estimate.

**Official hold-out:** S23–S27 are used only once, for `predictions.csv`,
after `EXPECTED_SCORE.md` is committed.

**Preprocessing configurations compared on S1–S10 so far:** 4 — identity,
3-sample causal moving average, P1 per-channel window RMS, P2 global window
RMS. Planned: P3 per-subject calibration (5 in total). Feature and classifier
comparisons are counted separately by their owners and summed in the final
report.

**Noise floor (2026-11-16):** the unchanged baseline was run with seeds 0–4 on
the same S1–S10 folds (`experiment_seed_noise.py`, log `seed_noise_run.txt`).
Subject-mean macro-F1 varied by at most 0.001 within-subject (0.8016, SD 0.0005)
and 0.003 new-subject (0.1586, SD 0.0013). Seed variation is therefore
negligible; the limiting uncertainty is between subjects. Every comparison is
therefore judged by its paired per-subject change and that change's standard
error (paired SD / √10), plus the count of subjects that improved, not by the
seed spread. A change within about 2 SE is reported as no measurable difference.

## Revisions — the ones that went **backwards** (Criterion 9's actual evidence)

Adding iterations forward is a to-do list. What this section wants is the place a number
downstream sent you back **up** the pipeline. One row is enough; two is a good project.
The notebook's "Decision points on this track" section has a symptom → stage table to
diagnose from.

| # | The downstream result that triggered it | Which earlier decision it indicted | What you changed | What happened to the metric |
|---|---|---|---|---|
| R1 | Within/new-subject gap with identity preprocessing (row 3, 2026-11-07): within-subject mean macro-F1 0.802 vs new-subject 0.158; per-window normalization (P1/P2, row 6) did not narrow it (P1 within 0.802→0.528; P2 new-subject −0.012, ≈1 SE). | Stage 2: identity preprocessing, on which the feature experiments (iteration 2) and RF tuning (row 5) were built. P1/P2 were tested candidates, not adopted, and are reported as falsified alternatives. | Returned to stage 2 and added per-subject calibration (P3, row 8): one scale per channel and subject from that subject's repetition 1 (simulated calibration, repetition index only, no labels); plan and decision rule committed before evaluation. Downstream choices (features, model) are re-checked on top of P3 in the merge. | New-subject (calibration setting) mean macro-F1 0.158 → 0.195 on repetitions 2–10, paired +0.037 (SE 0.014, 2.6 SE), 8/10 subjects improved; within-subject unchanged (0.812). The gap remains large. |

## Who did what

One line per person per iteration — the honest-disclosure requirement of §16.7, and the evidence
`INDIVIDUAL_ASSESSMENT.md` asks for. The seven modules do **not** have to map one-to-one onto
people: one person may own several modules, two people may share one, and ownership may rotate
between iterations. Record what actually happened.

| Iteration | Who | Modules / tasks owned | Reviewed by |
|---|---|---|---|
| 1 | Erina | Baseline execution on real Ninapro DB1 data; evaluation of within-subject and new-subject macro-F1; results logging | Vera |
| 2 | Erina | Implemented configurable causal moving-average preprocessing; verified baseline preservation, numerical correctness, causality within windows, non-mutation, and integration with the real Ninapro feature pipeline; evaluated both required classification modes and documented the results. | Pending team review |
| 3 | Mostafa | Implemented and evaluated RMS ablation, MAV/RMS correlation and IQR features; compared within-subject and new-subject results; documented findings. | Pending team review |
| 3 | Erina | Expanded and validated the development dataset (S1–S10); verified exclusion of official hold-out subjects; reran the identity baseline under within-subject and new-subject evaluation; analyzed subject-level performance variability and documented results. | Pending team review |
| 4 | Erina | Investigated inter-subject and inter-channel EMG amplitude variation; implemented P1 per-channel RMS and P2 global RMS normalization; validated both on 27,575 real windows; verified existing preprocessing behavior; documented methods, limitations, and experimental decisions. Commit: `17373b7`. | Pending team review |
| 5 | Vera | Conducted Random Forest hyperparameter tuning on Ninapro DB1 E1 using S1–S10 and Leave-One-Subject-Out evaluation. Tested min_samples_leaf, max_depth, and max_features across four experiments. Identified a provisional configuration achieving mean macro-F1 0.175 (SD 0.068), compared with baseline 0.160 (SD 0.060). Documented results and model selection. | Pending team review |
| 6 | Erina | Ran the downstream classification comparison of identity vs P1 vs P2 in both evaluation modes on S1–S10 (`experiment_normalization_evaluation.py`); paired per-subject analysis; rejected P1, did not adopt P2; documented the development/confirmation subject split. | Pending team review |
| 7 | Erina | Designed, registered and implemented P3 per-subject calibration; wrote 8 correctness tests; evaluated vs baseline on identical windows in both modes; paired per-subject analysis; adopted P3. | Pending team review |
| 8 | Erina | Evaluation (module 7, reporting): measured the noise floor by rerunning the unchanged baseline with seeds 0–4 on the same S1–S10 folds in both modes; established the rule of judging comparisons by paired per-subject change and its SE; documented results. | Pending team review |
| 9 | Erina | Preprocessing (module 2): spectrum check of the continuous S1–S10 envelope with Welch PSD; showed no powerline or narrowband interference; decided not to apply a denoising filter; documented findings and figure. | Pending team review |
| 10 | Erina | Preprocessing (module 2): reran the 3-sample causal moving average on S1–S10 with the same setup as P1/P2 for a consistent comparison in both modes; paired per-subject analysis; confirmed no measurable difference; documented results and the preprocessing summary. | Pending team review |
| 11 | Vera | Implemented and evaluated Linear SVM and RBF-SVM as alternatives to Random Forest using S1–S10 and Leave-One-Subject-Out evaluation. Applied StandardScaler within each training fold to prevent data leakage. Linear SVM achieved mean macro-F1 0.175 (SD 0.077), while RBF-SVM achieved 0.169 (SD 0.060). Compared results against the tuned RF and documented the provisional findings. | Pending team review |
| 12 | Vera | Completed within-subject evaluation of the original and tuned Random Forest configurations using repetition-grouped five-fold cross-validation on S1–S10. Conducted paired per-subject analysis and identified a decrease in mean macro-F1 from 0.802 to 0.776 across all 10 subjects. Documented the trade-off between within-subject performance and new-subject generalisation. | Pending team review |
| 13 | Vera | Completed within-subject evaluation of LinearSVC and RBF-SVM using unchanged model configurations and fold-specific StandardScaler fitting. Compared all four classifier configurations across both evaluation modes. Identified that RBF-SVM performed worse than LinearSVC for all 10 subjects in within-subject evaluation. Documented results, generalisation gaps and provisional classifier decisions. | Pending team review |
| 12 | Erina, Vera, Mostafa | Integrated preprocessing, feature options (from Mostafa's experiments) and model options (from Vera's experiments) into one config-driven pipeline; wrote the runner (both modes, full metric panel, confusion matrices, calibration-setting labels) and the paired comparison script; ran the regression checks. | Pending team review |

## Final numbers (fill in once, at the end)

| | Value | Under what split |
|---|---|---|
| Primary metric, development (mean + spread) |  |  |
| Secondary metrics (macro-F1 / balanced accuracy / per-class recall) |  |  |
| Held-out set — **scored once, never tuned against** |  |  |
| Supplied baseline, same harness |  |  |
| Yardstick from the dataset card (human ceiling / benchmark / chance) |  |  |
| **Configurations compared** before settling (a number) |  | on DEV folds / on the evaluation folds — say which |
| How option comparison was kept separate from final reporting |  | *e.g.* "separate DEV groups" / "budget of 6, fixed in advance" |

*Grading: `CAPSTONE_REPORT_RUBRIC.md` (team, 30 pts) and `INDIVIDUAL_ASSESSMENT.md`
(individual, 10 pts).*
