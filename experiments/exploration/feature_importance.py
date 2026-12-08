"""Feature importance of the frozen final pipeline (analysis only).

Trains the frozen final configuration (configs/f3_final_allwindows.json) on all
windows of S1-S22, exactly as make_submission.py does, and reads the Random
Forest's impurity-based feature importances. Nothing is changed in the model and
no hold-out data are used. Writes:
  results/feature_importance.csv     importance of each of the 50 features
  figures/feature_importance.png     importance summed per feature type and per channel

Run from the repository root:
  python -m experiments.exploration.feature_importance --train-dir ~/cm2013_data/train
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from emg_ninapro import EMGNinaproTrack
from run_pipeline import load_subjects

FINAL_CONFIG = "configs/f3_final_allwindows.json"
TRAIN_SUBJECTS = list(range(1, 23))
FEATURES = ["MAV", "RMS", "WL", "VAR", "MNF"]      # per channel, in extract_features order
N_CH = 10


def importances(model):
    clf = model.clf
    est = clf.named_steps["clf"] if hasattr(clf, "named_steps") else clf
    return np.asarray(est.feature_importances_, dtype=float)


def main(argv=None, recs=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--train-dir", default="~/cm2013_data/train")
    ap.add_argument("--out-csv", default="results/feature_importance.csv")
    ap.add_argument("--out-fig", default="figures/feature_importance.png")
    a = ap.parse_args(argv)

    track = EMGNinaproTrack()
    cfg = json.loads(Path(FINAL_CONFIG).read_text())["cfg"]
    if recs is None:
        recs = load_subjects(track, str(Path(a.train_dir).expanduser()), TRAIN_SUBJECTS)
    model = track.train_baseline(recs, cfg=cfg)
    imp = importances(model)
    if imp.size != len(FEATURES) * N_CH:
        raise SystemExit(f"Expected {len(FEATURES) * N_CH} features, got {imp.size}")
    grid = imp.reshape(N_CH, len(FEATURES))        # rows: channel, cols: feature type

    Path(a.out_csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["channel", "feature", "importance"])
        for c in range(N_CH):
            for k, name in enumerate(FEATURES):
                w.writerow([f"CH{c + 1}", name, f"{grid[c, k]:.5f}"])

    per_type = grid.sum(axis=0)
    per_ch = grid.sum(axis=1)
    print("Importance per feature type:", {n: round(float(v), 3) for n, v in zip(FEATURES, per_type)})
    print("Importance per channel:", {f"CH{c + 1}": round(float(v), 3) for c, v in enumerate(per_ch)})

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.2), gridspec_kw={"width_ratios": [1, 2]})
    ax1.bar(FEATURES, per_type, color="#2f6db3")
    ax1.set_ylabel("Importance (sum over channels)")
    ax1.set_title("Per feature type", fontsize=10)
    ax2.bar([f"CH{c + 1}" for c in range(N_CH)], per_ch, color="#2f6db3")
    ax2.set_ylabel("Importance (sum over features)")
    ax2.set_title("Per channel", fontsize=10)
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=8)
    fig.tight_layout()
    Path(a.out_fig).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out_fig, dpi=200)
    print(f"Saved {a.out_csv} and {a.out_fig}")


if __name__ == "__main__":
    main()
