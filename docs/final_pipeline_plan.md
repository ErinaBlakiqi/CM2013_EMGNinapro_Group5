## Merge protocol (written 2026-11-24, before any combined run)

**Evaluation protocol for every comparison from now on**
- Development set S1–S10 (E1) only. S11–S22 are not used for any decision;
  the final pipeline and the supplied baseline are run on them once at the end.
- Same scored windows for every configuration: repetition 1 of each subject is
  calibration data (used only by P3 to compute its scale, never trained on or
  scored); repetitions 2–10 are trained on and scored. Identical folds.
- Both evaluation modes, side by side: within-subject (repetition-grouped CV)
  and new-subject (leave-one-subject-out). Seed 0.
- Decision rule: adopt a change only if its paired per-subject new-subject
  change exceeds 2 SE (paired SD / √10), and within-subject performance does
  not drop by more than 2 SE without a stated reason. A gain that appears only
  within-subject is not counted as an improvement.
- Every new-subject number is labelled with its setting: "no calibration"
  (nothing beyond the window) or "calibration" (P3: scale from repetition 1,
  selected by repetition index only, no movement labels; simulated, because
  repetition 1 of each gesture is spread across the E1 recording).
- Data `~/cm2013_data/train`; environment `requirements-lock.txt`.

**Starting point B0:** P3 (`preprocess="subject_calibration"`) + 50 baseline
features + default Random Forest, `select="none"`
(already measured: within 0.812, new-subject calibration 0.195).

**Integration check before any comparison:** the merged code must reproduce
existing results exactly (identity + default RF 0.802 / 0.158 on all windows;
P3 + default RF 0.812 / 0.195 on repetitions 2–10; Mostafa's IQR and relative
RMS, Vera's tuned RF and SVM under their original setups).

**Planned comparisons (one change at a time, in this order):**
1. B0 vs B0 + IQR features (Mostafa's feature)
2. B0 vs B0 + relative RMS (Mostafa's feature); expected to matter less on top
   of P3, since both remove amplitude scale
3. Spectral estimation: mean frequency from the raw rFFT magnitude spectrum vs
   from an autoregressive (AR) PSD, which suits 20-sample windows (Chapter 7)
4. Best so far: default RF vs tuned RF (Vera's chosen setting:
   min_samples_leaf=10, max_depth=10, max_features="log2", balanced); no
   re-tuning
5. Best so far: best RF vs linear SVM and RBF SVM (Vera's settings, C=1,
   gamma="scale", scaler inside each training fold)
6. Final pipeline with P3 vs the same pipeline without P3, to measure what
   calibration contributes once everything is combined

No configurations beyond this list without a written reason added here first.

**Configurations compared before the merge:** preprocessing 5 (Erina);
features 3: RMS removal, IQR, relative RMS (Mostafa); Random Forest settings
13 (Vera); SVM 2 (Vera). Total before the merge: 23. Reported openly because
it exceeds the suggested 10–15; protected by the S1–S10 development set and
the single confirmation run on S11–S22.

**Comparison 7 (added 2026-11-26, before running it):** LinearSVC (one-vs-rest,
C=1), a faster linear classifier than the SVC tested in comparison 5, and its
combination with relative RMS. To test it one change at a time, two steps are
registered:
7a: B0 vs B0 with LinearSVC (model changed);
7b: 7a vs 7a with relative RMS (features changed), also compared against B0.
Each is judged with the same 2 SE rule on the same windows and folds. Both are
run regardless of 7a's outcome, because relative RMS may interact with a linear
model differently than with the Random Forest (comparison 2). These are the last
configurations; nothing further will be added.
