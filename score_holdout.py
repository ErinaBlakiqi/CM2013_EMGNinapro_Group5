"""Score the committed hold-out predictions ONCE (optional self-scoring).

Allowed by HOLDOUT_EVALUATION.md: predictions.csv was written by the frozen
model after EXPECTED_SCORE.md was committed, and committed before this script
was run. This script fits nothing and changes nothing: it scores the existing
predictions.csv with the course's score_submission() (the instructor's scorer)
and saves the metrics to holdout_score.json. Run it once; report the result
whatever it is.

Usage (from the repo root):
  python score_holdout.py --holdout-dir ~/cm2013_data/holdout --pred predictions.csv
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from emg_ninapro import EMGNinaproTrack, HOLDOUT_SUBJECTS


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--holdout-dir", default="~/cm2013_data/holdout")
    ap.add_argument("--pred", default="predictions.csv")
    ap.add_argument("--out", default="holdout_score.json")
    a = ap.parse_args(argv)

    # predictions.csv must be committed and unchanged, so the score belongs to a known file
    if not subprocess.check_output(["git", "log", "--oneline", "--", a.pred], text=True).strip():
        raise SystemExit(f"{a.pred} is not committed. Commit it before scoring.")
    if subprocess.check_output(["git", "status", "--porcelain", "--", a.pred], text=True).strip():
        raise SystemExit(f"{a.pred} has uncommitted changes. Scoring refused.")
    pred_commit = subprocess.check_output(["git", "log", "-1", "--format=%h", "--", a.pred], text=True).strip()

    track = EMGNinaproTrack()
    holdout = track.load(str(Path(a.holdout_dir).expanduser()))
    ids = sorted(int(r.group[1:]) for r in holdout)
    if ids != list(HOLDOUT_SUBJECTS):
        raise SystemExit(f"Hold-out folder must contain exactly S23-S27, found {ids}.")

    rep = track.score_submission(a.pred, holdout)

    per_subject = {r["group"]: round(float(r["macro_f1"]), 4) for r in rep["per_group"]}
    vals = list(per_subject.values())
    import numpy as np
    out = {
        "predictions_file": a.pred,
        "predictions_commit": pred_commit,
        "scorer": "score_submission() from the course adapter",
        "mode": "new-subject (model trained on S1-S22, hold-out S23-S27 unseen)",
        "n_windows": int(len(rep["y_true"])),
        "pooled": {k: round(float(rep[k]), 4) for k in
                   ("macro_f1", "cohens_kappa", "balanced_accuracy", "accuracy") if k in rep},
        "subject_macro_f1": per_subject,
        "subject_macro_f1_mean": round(float(np.mean(vals)), 4),
        "subject_macro_f1_sd": round(float(np.std(vals, ddof=1)), 4),
        "summary": rep["summary"],
        "registered_expectation": "0.261 +/- 0.063 (EXPECTED_SCORE.md, commit 4352ea0)",
    }
    Path(a.out).write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))
    print(f"Saved {a.out}. This was the one scoring run; do not change the model or re-predict.")


if __name__ == "__main__":
    sys.exit(main())
