# EMG gesture recognition — Ninapro DB1 (CM2013 capstone, Group T5)

Classifies 12 finger gestures (Ninapro DB1, exercise E1) from 10-channel surface-EMG
envelopes at 100 Hz, evaluated in both required modes: **within-subject**
(repetition-grouped cross-validation) and **new-subject** (leave-one-subject-out).

**Final pipeline:** per-subject calibration (P3) → 50 features per window (MAV, RMS,
waveform length, variance, FFT mean frequency per channel) → no feature selection →
Random Forest (200 trees, balanced class weights). Every choice and every alternative we
tried is logged in [RESULTS.md](RESULTS.md).

**Calibration (P3).** Each subject's channels are divided by their RMS over that subject's
calibration data: repetition 1 of every gesture, selected by repetition index only (movement
labels are never used) and taken from no other subject. In a real device this corresponds to
a short session in which a new user is prompted through each gesture once before use. In
our offline evaluation the calibration is *simulated*: in Ninapro E1 the ten repetitions of
each gesture are recorded back to back, so repetition 1 of later gestures occurs during the
session rather than before it. New-subject results are therefore reported in two settings,
always labelled:

- **No calibration** (supplied baseline): nothing beyond the window being classified.
- **Calibration:** P3 scale from repetition 1, which is never trained on or scored
  (`"windows": "calibration_split"` in the configs; repetitions 2–10 are scored).

The hold-out is scored on every window, including repetition 1, so its score is not a pure
calibration number; `configs/f3_final_allwindows.json` gives the cross-validated estimate
computed the same way.

## Setup

Python 3.11 (all reported numbers were produced with Python 3.11.9):

```bash
git clone https://github.com/ErinaBlakiqi/CM2013_EMGNinapro_Group5.git
cd CM2013_EMGNinapro_Group5
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-lock.txt
```

The lock file pins the exact versions used for all reported numbers.

Tests (the track's smoke test and the adapter's contract tests):

```bash
pip install pytest
pytest -q tests
```

## Data

Data is kept **outside** the repository. Download the 22 training subjects (S1–S22, exercise
E1) into `~/cm2013_data/train`; the hold-out subjects S23–S27 are skipped automatically:

```bash
python -c "import os; from emg_ninapro import EMGNinaproTrack; EMGNinaproTrack().download(os.path.expanduser('~/cm2013_data/train'), subset=range(1, 23))"
```

Ninapro DB1: Atzori M, et al. Sci Data (2014), CC BY-NC-ND.

## Reproducing the final numbers

Entry point: `run_pipeline.py`. It runs one configuration from `configs/` through all
pipeline stages, evaluates both modes, and saves the full metric panel.

```bash
# Final pipeline and supplied baseline, scored on repetitions 2–10 (calibration setting)
python run_pipeline.py --config configs/f1_final_calibration.json --subjects 1-22
python run_pipeline.py --config configs/f2_baseline_nocalibration.json --subjects 1-22

# Same, scored on all windows (as the hold-out is scored)
python run_pipeline.py --config configs/f3_final_allwindows.json --subjects 1-22
python run_pipeline.py --config configs/f4_supplied_baseline_allwindows.json --subjects 1-22

# Paired per-subject comparison (change, SE, decision rule)
python compare_results.py ~/cm2013_data/merged_results/S1-S22/f2_baseline_nocalibration \
                          ~/cm2013_data/merged_results/S1-S22/f1_final_calibration
```

Use `--subjects 11-22` for the confirmation subjects and `--subjects 1-10` for the
development subjects. `--data-dir` changes the data folder (default `~/cm2013_data/train`).

Results are written to `~/cm2013_data/merged_results/S<first>-S<last>/<config>/`:
`summary.json` (all metrics, config, subjects, calibration setting, git commit),
`per_subject.csv`, `confusion_<mode>.csv/.png`, `per_class_<mode>.csv`.

Our own outputs of these runs are committed in `results/merged_results/` (and the terminal
output in `results/run_logs/`), so a re-run can be compared file by file. Differences in the
last digits across machines are normal; anything smaller than the spread across subjects is noise.

**Hold-out predictions** (run once, after `EXPECTED_SCORE.md` is committed):

```bash
python make_submission.py --train-dir ~/cm2013_data/train --holdout-dir ~/cm2013_data/holdout --out predictions.csv
```

It trains the frozen final pipeline on S1–S22, downloads the hold-out subjects S23–S27
into a separate folder outside the repository (only if they are not there yet), and writes
`predictions.csv` (`record,epoch,label`) with the course's `write_submission()`; the hold-out
labels are never read. It refuses to run if `EXPECTED_SCORE.md` is not committed or the code
has uncommitted changes.

**Hold-out score** (optional self-scoring, run once, after `predictions.csv` is committed):

```bash
python score_holdout.py --holdout-dir ~/cm2013_data/holdout --pred predictions.csv
```

It scores the committed `predictions.csv` with the course's `score_submission()` and saves the
result to `holdout_score.json`. It fits nothing and refuses to run if `predictions.csv` is not
committed or has changed.

## Pipeline stages

| Stage | Where |
|---|---|
| 1. Load | `EMGNinaproTrack.load()`, `run_pipeline.load_subjects()` (refuses hold-out subjects) |
| 2. Preprocess | `EMGNinaproTrack.preprocess()`, `cfg["preprocess"]` |
| 3. Features | `EMGNinaproTrack.extract_features()`, `cfg["features"]`, `cfg["mnf"]` |
| 4. Selection | `cfg["select"]`, fitted inside each training fold |
| 5. Classifier | `build_model()` in `emg_ninapro.py`, `cfg["model"]`; scaler fitted inside each training fold |
| 6. Inference | `infer()` / `write_submission()`, used by `make_submission.py` |
| 7. Report | `run_pipeline.save_report()`, `compare_results.py` |

## Evaluation

- **Split unit:** *subject* for new-subject evaluation (leave-one-subject-out;
  `loso_max_groups` keeps this for 22 subjects) and *repetition* for within-subject
  evaluation (repetition-grouped 5-fold cross-validation inside each subject). Windows from
  one repetition never appear in both training and test data.
- **Everything that learns is fitted inside the training folds:** the scaler, feature
  selection and classifier are refitted in every fold. P3's scale uses only the test subject's
  own repetition 1 (no labels, no other subject).
- **Metrics:** macro-F1 (primary) and Cohen's κ, plus balanced accuracy, accuracy, confusion
  matrix and per-class recall, each with its spread across subjects, for both modes.
- **Repeatability:** fixed seed (`"seed": 0` in every config) and pinned package versions
  (`requirements-lock.txt`); a re-run gives the same numbers.
- **Subjects:** development and design comparisons on S1–S10; final numbers on all 22
  training subjects S1–S22 (and separately on S11–S22, which were not used for any design
  decision); hold-out S23–S27 used once, for `predictions.csv`.

## Repository layout

```
RESULTS.md              iteration log, decision log, revisions, who did what
emg_ninapro.py          the EMG track: preprocessing, features, models (adapter-based)
adapter.py, report.py   course scaffold (evaluation harness, metrics)
run_pipeline.py         entry point: one config, both modes, full metric panel
compare_results.py      paired comparison of two saved runs
make_submission.py      hold-out predictions.csv
score_holdout.py        one-time scoring of predictions.csv (result: holdout_score.json)
configs/                every configuration in RESULTS.md (r* = regression checks,
                        m* = merge comparisons, f* = frozen final runs)
experiments/            earlier experiment scripts, by stage (preprocessing, features,
                        model, exploration); run from the repo root, e.g.
                        python -m experiments.preprocessing.experiment_p3_calibration --subjects 10
docs/                   detailed notes per stage and the merge protocol
                        (final_pipeline_plan.md); docs/course/ = track instructions
figures/                figures
results/                outputs behind RESULTS.md: merged_results/ (run_pipeline.py runs per subject set and config), experiment_results/ (earlier experiment scripts), run_logs/ (terminal output of each run)
notebooks/, src/, tests/  course notebook, helper package and tests
```

## Team

Erina Blakiqi, Vera Lindblad, Mostafa Alkousa — contributions per iteration are listed in
[RESULTS.md](RESULTS.md) ("Who did what").
