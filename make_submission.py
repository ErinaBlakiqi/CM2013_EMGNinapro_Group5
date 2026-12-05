"""Hold-out submission — run ONCE, after EXPECTED_SCORE.md is committed.

Trains the frozen final pipeline (configs/f3_final_allwindows.json: P3 + 50
baseline features + FFT mean frequency + default RF) on ALL windows of the 22
training subjects S1-S22, then predicts the hold-out subjects S23-S27 with the
frozen inference path (module 6) and writes predictions.csv via the course's
write_submission(). Hold-out labels are never read. P3 computes each hold-out
subject's scale from that subject's own repetition 1 (repetition index only, no
labels): the same rule used for test subjects in cross-validation.

Usage (from the repo root):
  python make_submission.py --train-dir ~/cm2013_data/train \
                            --holdout-dir ~/cm2013_data/holdout --out predictions.csv

The hold-out is downloaded into --holdout-dir (keep it OUTSIDE the repository)
only if it is not there yet. Refuses to run if EXPECTED_SCORE.md is not
committed, or if the code has uncommitted changes.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from emg_ninapro import EMGNinaproTrack, HOLDOUT_SUBJECTS
from run_pipeline import load_subjects

FINAL_CONFIG = "configs/f3_final_allwindows.json"
TRAIN_SUBJECTS = list(range(1, 23))


def _git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def check_registration():
    """EXPECTED_SCORE.md must be committed, and the code must match a commit."""
    if not _git("log", "--oneline", "--", "EXPECTED_SCORE.md"):
        raise SystemExit("EXPECTED_SCORE.md is not committed yet. Commit it BEFORE predicting the hold-out.")
    dirty = [l for l in _git("status", "--porcelain", "--untracked-files=no").splitlines()
             if l[3:].endswith((".py", ".json"))]
    if dirty:
        raise SystemExit("Uncommitted code/config changes: " + ", ".join(l[3:] for l in dirty)
                         + ". Commit them first so predictions.csv comes from a known commit.")
    return _git("rev-parse", "--short", "HEAD")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train-dir", default="~/cm2013_data/train")
    ap.add_argument("--holdout-dir", default="~/cm2013_data/holdout")
    ap.add_argument("--out", default="predictions.csv")
    a = ap.parse_args(argv)

    commit = check_registration()
    cfg = json.loads(Path(FINAL_CONFIG).read_text())["cfg"]
    print(f"Commit {commit} | final cfg {cfg}")

    track = EMGNinaproTrack()
    train = load_subjects(track, a.train_dir, TRAIN_SUBJECTS)          # refuses hold-out ids
    print("Training subjects:", sorted(r.group for r in train),
          "| windows:", sum(len(r.labels) for r in train))
    model = track.train_baseline(train, cfg=cfg)                      # all windows, S1-S22

    holdout_dir = Path(a.holdout_dir).expanduser()
    if not list(holdout_dir.rglob("*_E1.mat")):
        track.download_holdout(str(holdout_dir))
    holdout = track.load(str(holdout_dir))
    ids = sorted(int(r.group[1:]) for r in holdout)
    if ids != list(HOLDOUT_SUBJECTS):
        raise SystemExit(f"Hold-out folder must contain exactly S23-S27, found {ids}.")
    print("Hold-out subjects:", [f"S{i}" for i in ids], "| windows:", sum(len(r.labels) for r in holdout))

    track.write_submission(holdout, a.out, model)                     # labels never read
    n = sum(1 for _ in open(a.out)) - 1
    print(f"Wrote {a.out}: {n} predictions (record, epoch, label) from commit {commit}. "
          "Do not score it yourself, and do not change the model afterwards.")


if __name__ == "__main__":
    sys.exit(main())
