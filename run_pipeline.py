"""Merged pipeline runner — EMG gesture recognition, Ninapro DB1 exercise E1.

Runs ONE configuration (a JSON file in configs/) through the seven pipeline
stages and evaluates it in both required modes:

  1. load        EMGNinaproTrack.load()           (+ hold-out check)
  2. preprocess  cfg["preprocess"]                (identity | P3 subject_calibration | ...)
  3. features    cfg["features"], cfg["mnf"]      (baseline | +IQR | relative RMS; FFT | AR)
  4. selection   cfg["select"]                    (fit inside every training fold)
  5. classifier  cfg["model"]                     (default/tuned RF, linear/RBF SVM; scaler inside fold)
  6. inference   EMGNinaproTrack.infer()          (frozen path, used for predictions.csv)
  7. report      full metric panel per mode, saved to the output folder

Window sets ("windows" in the config):
  calibration_split  repetition 1 of every subject is calibration data: used
                     only by P3 to compute its scale, never trained on or
                     scored. Repetitions 2-10 are trained on and scored.
                     Used for ALL comparisons (merge protocol).
  all                every window is trained on and scored (the hold-out is
                     scored this way; used for the EXPECTED_SCORE estimate).

Usage:
  python run_pipeline.py --config configs/m0_B0.json --subjects 1-10
  python run_pipeline.py --config configs/m0_B0.json --subjects 1-10 --data-dir ~/cm2013_data/train

Outputs in <output-root>/<subjects>/<config name>/:
  summary.json, per_subject.csv, per_class_<mode>.csv,
  confusion_<mode>.csv, confusion_<mode>.png
"""
import argparse
import csv
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import sklearn

from adapter import Recording
from emg_ninapro import EMGNinaproTrack, HOLDOUT_SUBJECTS

MODES = ("within_subject", "new_subject")
MODE_LABEL = {"within_subject": "within-subject (repetition-grouped CV)",
              "new_subject": "new-subject (leave-one-subject-out)"}
METRICS = ("macro_f1", "cohens_kappa", "balanced_accuracy", "accuracy")
WINDOW_SETS = ("calibration_split", "all")


# ----------------------------------------------------------------- helpers
def parse_subjects(spec):
    """'1-10' -> [1..10]; '11-22' -> [11..22]; '1,2,5' -> [1, 2, 5]."""
    out = []
    for part in str(spec).split(","):
        if "-" in part:
            a, b = part.split("-")
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return sorted(set(out))


def calibration_setting(cfg, windows):
    """Label required by the professor for every new-subject number."""
    if cfg.get("preprocess") == "subject_calibration":
        if windows == "calibration_split":
            return "calibration (P3 scale from repetition 1, not scored; simulated)"
        return "calibration rule, all windows scored (repetition 1 also scored; not a pure calibration number)"
    return "no calibration (nothing beyond the window)"


def git_commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:                                             # noqa: BLE001
        return "unknown"


def git_dirty():
    try:
        out = subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"],
                                      text=True, stderr=subprocess.DEVNULL)
        return bool(out.strip())
    except Exception:                                             # noqa: BLE001
        return None


# ------------------------------------------------------------- stage 1: load
def load_subjects(track, data_dir, subjects):
    """Load exactly the requested subjects' E1 recordings; refuse hold-out subjects."""
    data_dir = Path(data_dir).expanduser()
    if any(s in HOLDOUT_SUBJECTS for s in subjects):
        raise ValueError(f"Hold-out subjects {HOLDOUT_SUBJECTS} must never be used here.")
    files = sorted(data_dir.rglob("*_E1.mat"))
    found = {}
    for p in files:
        m = re.match(r"S(\d+)_", p.name)
        if m:
            found.setdefault(int(m.group(1)), []).append(p)
    missing = [s for s in subjects if s not in found]
    if missing:
        raise ValueError(f"Missing E1 files for subjects {missing} in {data_dir}")
    dup = [s for s in subjects if len(found[s]) > 1]
    if dup:
        raise ValueError(f"More than one E1 file for subjects {dup} in {data_dir}")
    # Keep the loader's own order (file-name order: S10, S1, S2, ...). The order
    # of the training rows changes the Random Forest's bootstrap samples, so
    # re-sorting would give slightly different new-subject numbers than all
    # earlier experiments, which used this same order.
    recs = [r for r in track.load(str(data_dir)) if int(r.group[1:]) in subjects]
    track.assert_no_holdout(recs)
    if sorted(int(r.group[1:]) for r in recs) != subjects:
        raise ValueError("Loaded recordings do not match the requested subjects.")
    return recs


def split_calibration(rec):
    """Window set 'calibration_split': remove repetition 1 (the lowest repetition
    number) from the windows that are trained on and scored, and keep its
    windows in meta["calibration_emg"] so P3 computes its scale from them only.
    Selected by repetition index, never by movement label. Applied to every
    subject and every configuration, so all comparisons use identical windows."""
    reps = np.asarray(rec.meta["rep"])
    calib_rep = int(reps.min())
    keep = reps != calib_rep
    emg = np.asarray(rec.epochs["emg"])
    meta = dict(rec.meta)
    meta["rep"] = reps[keep]
    meta["calibration_emg"] = emg[~keep]
    meta["calibration_rep"] = calib_rep
    return Recording(group=rec.group, fs=rec.fs, epochs={"emg": emg[keep]},
                     labels=np.asarray(rec.labels)[keep], meta=meta)


# --------------------------------------------------- stages 2-5 + evaluation
def evaluate_config(track, recs, cfg):
    """Stages 2-5 run inside EMGNinaproTrack.evaluate_modes(): preprocess and
    features once per recording (stateless / per-subject calibration only),
    then selection + scaler + classifier refit inside every training fold."""
    return track.evaluate_modes(recs, cfg=cfg)


# ------------------------------------------------------------ stage 7: report
def save_report(results, cfg, config_name, windows, subjects, recs, out_dir, classes):
    from sklearn.metrics import confusion_matrix, classification_report

    out_dir.mkdir(parents=True, exist_ok=True)
    setting = calibration_setting(cfg, windows)
    summary = {
        "config": config_name, "cfg": cfg, "windows": windows,
        "subjects": [f"S{s}" for s in subjects],
        "n_scored_windows": int(sum(len(r.labels) for r in recs)),
        "new_subject_setting": setting,
        "git_commit": git_commit(), "uncommitted_changes": git_dirty(),
        "python": platform.python_version(), "numpy": np.__version__,
        "scikit_learn": sklearn.__version__, "modes": {},
    }
    subject_rows = {}
    for mode in MODES:
        rep = results[mode]
        sp = rep["spread"]["macro_f1"]
        summary["modes"][mode] = {
            "label": MODE_LABEL[mode] + ("; " + setting if mode == "new_subject" else ""),
            "pooled": {m: round(float(rep[m]), 4) for m in METRICS},
            "subject_macro_f1": {k: round(float(sp[k]), 4) for k in ("mean", "std", "min", "max")},
            "summary_text": rep["summary"],
        }
        for row in rep["per_group"]:
            subject_rows.setdefault(row["group"], {})[mode] = float(row["macro_f1"])

        y_true, y_pred = np.asarray(rep["y_true"]), np.asarray(rep["y_pred"])
        cm = confusion_matrix(y_true, y_pred, labels=classes)
        with open(out_dir / f"confusion_{mode}.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["true \\ predicted"] + classes)
            for c, row in zip(classes, cm):
                w.writerow([c] + row.tolist())
        cr = classification_report(y_true, y_pred, labels=classes, output_dict=True, zero_division=0)
        with open(out_dir / f"per_class_{mode}.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["class", "precision", "recall", "f1", "support"])
            for c in classes:
                w.writerow([c] + [round(cr[c][k], 4) for k in ("precision", "recall", "f1-score")]
                           + [int(cr[c]["support"])])
        _plot_confusion(cm, classes, out_dir / f"confusion_{mode}.png",
                        f"{config_name}: {MODE_LABEL[mode]}\n" +
                        (setting if mode == "new_subject" else "") +
                        f"\npooled macro-F1 {rep['macro_f1']:.3f}, subject mean "
                        f"{sp['mean']:.3f} (SD {sp['std']:.3f})")

    with open(out_dir / "per_subject.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["subject", "within_subject_macro_f1", "new_subject_macro_f1"])
        for g in sorted(subject_rows, key=lambda s: int(s[1:])):
            w.writerow([g] + [round(subject_rows[g].get(m, float("nan")), 4) for m in MODES])
    with open(out_dir / "summary.json", "w") as fh:
        json.dump(summary, fh, indent=2)
    return summary


def _plot_confusion(cm, classes, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    norm = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    im = ax.imshow(norm, vmin=0, vmax=1, cmap="Blues")
    ax.set_xticks(range(len(classes)), classes, rotation=90, fontsize=7)
    ax.set_yticks(range(len(classes)), classes, fontsize=7)
    ax.set_xlabel("Predicted gesture")
    ax.set_ylabel("True gesture")
    for i in range(len(classes)):
        for j in range(len(classes)):
            ax.text(j, i, f"{norm[i, j]:.2f}", ha="center", va="center", fontsize=5,
                    color="white" if norm[i, j] > 0.5 else "black")
    ax.set_title(title, fontsize=8)
    fig.colorbar(im, ax=ax, label="row-normalised (recall)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# -------------------------------------------------------------------- main
def run(config_path, subjects_spec="1-10", data_dir="~/cm2013_data/train",
        output_root="~/cm2013_data/merged_results"):
    config = json.loads(Path(config_path).read_text())
    name, cfg = config["name"], dict(config["cfg"])
    windows = config.get("windows", "calibration_split")
    if windows not in WINDOW_SETS:
        raise ValueError(f"windows must be one of {WINDOW_SETS}")
    subjects = parse_subjects(subjects_spec)

    print("Python", platform.python_version(), "| numpy", np.__version__,
          "| scikit-learn", sklearn.__version__, "| commit", git_commit(),
          "(uncommitted changes!)" if git_dirty() else "")
    print(f"Config: {name}  cfg={cfg}  windows={windows}")

    track = EMGNinaproTrack()
    recs = load_subjects(track, data_dir, subjects)
    if windows == "calibration_split":
        recs = [split_calibration(r) for r in recs]
    print("Subjects:", [r.group for r in recs], "| scored windows:",
          sum(len(r.labels) for r in recs))

    results = evaluate_config(track, recs, cfg)
    out_dir = (Path(output_root).expanduser() / f"S{subjects[0]}-S{subjects[-1]}" / name)
    summary = save_report(results, cfg, name, windows, subjects, recs, out_dir,
                          list(track.meta.classes))

    print(f"\nNew-subject setting: {summary['new_subject_setting']}")
    for mode in MODES:
        m = summary["modes"][mode]
        s = m["subject_macro_f1"]
        print(f"  {MODE_LABEL[mode]:40s} subject-mean macro-F1 {s['mean']:.3f} "
              f"(SD {s['std']:.3f}, range {s['min']:.3f}-{s['max']:.3f}) | pooled macro-F1 "
              f"{m['pooled']['macro_f1']:.3f}, kappa {m['pooled']['cohens_kappa']:.3f}, "
              f"balanced acc {m['pooled']['balanced_accuracy']:.3f}")
    print("Saved results to", out_dir)
    return out_dir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="JSON config in configs/")
    ap.add_argument("--subjects", default="1-10", help="e.g. 1-10 (development), 11-22, 1-22")
    ap.add_argument("--data-dir", default="~/cm2013_data/train")
    ap.add_argument("--output-root", default="~/cm2013_data/merged_results")
    a = ap.parse_args(argv)
    run(a.config, a.subjects, a.data_dir, a.output_root)


if __name__ == "__main__":
    sys.exit(main())