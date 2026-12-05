# Expected hold-out score (registered before the hold-out is opened)

**Frozen final model:** commit `4c819dd` (`configs/f3_final_allwindows.json`): P3 per-subject
calibration (scale from each subject's repetition 1) + 50 baseline features + FFT mean
frequency + default Random Forest (200 trees, balanced class weights), `select="none"`, seed 0.

**Expected hold-out score (track default metric, macro-F1, new-subject):**
**0.261 ± 0.063** (mean ± SD across folds).

- Split unit: **subject**; leave-one-subject-out cross-validation, **22 folds** (training
  subjects S1–S22, one subject held out per fold).
- Computed the same way the hold-out is scored: every window scored, including
  repetition 1; P3 scale computed from each test subject's own repetition 1 (repetition
  index only, no labels) — the same rule that will be applied to S23–S27.
- Range across folds: 0.074–0.346. Pooled macro-F1 0.269, Cohen's κ 0.207.

**Reported separately (not the hold-out estimate):**

| Setting (new-subject, S1–S22, 22 folds) | Macro-F1, mean ± SD |
|---|---|
| Calibration: repetition 1 used only for the P3 scale, not scored (repetitions 2–10 scored) | 0.259 ± 0.064 |
| No calibration, supplied baseline, all windows | 0.194 ± 0.056 |

Within-subject (repetition-grouped 5-fold CV, all windows): 0.794 ± 0.049; not used for the
hold-out, which is scored in new-subject mode only.