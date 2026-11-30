"""Paired comparison of two saved runs of run_pipeline.py (merge protocol rule).

Reads the per-subject results of two configurations that were run on the SAME
subjects and the SAME window set (checked), and reports for each mode the
paired per-subject change in macro-F1 (B minus A), its SD and standard error
(SD / sqrt(n)), how many subjects improved, and the verdict under the rule
written in the merge protocol:

  adopt B only if the paired new-subject change exceeds 2 SE, and
  within-subject performance does not drop by more than 2 SE.

Usage:
  python compare_results.py <result folder A (current best)> <result folder B (candidate)>
  e.g.
  python compare_results.py ~/cm2013_data/merged_results/S1-S10/m0_B0 \
                            ~/cm2013_data/merged_results/S1-S10/m1_B0_iqr
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

MODES = ("within_subject", "new_subject")


def load(folder):
    folder = Path(folder).expanduser()
    summary = json.loads((folder / "summary.json").read_text())
    per_subject = {}
    with open(folder / "per_subject.csv") as fh:
        for row in csv.DictReader(fh):
            per_subject[row["subject"]] = {m: float(row[f"{m}_macro_f1"]) for m in MODES}
    return summary, per_subject


def compare(folder_a, folder_b):
    sa, pa = load(folder_a)
    sb, pb = load(folder_b)
    for key in ("subjects", "windows", "n_scored_windows"):
        if sa[key] != sb[key]:
            raise SystemExit(f"Not comparable: '{key}' differs ({sa[key]} vs {sb[key]}). "
                             "Both runs must use the same subjects and window set.")
    subjects = sorted(pa, key=lambda s: int(s[1:]))
    n = len(subjects)
    print(f"A (current best): {sa['config']}  cfg={sa['cfg']}")
    print(f"B (candidate):    {sb['config']}  cfg={sb['cfg']}")
    print(f"Subjects {sa['subjects'][0]}-{sa['subjects'][-1]} (n={n}), windows={sa['windows']}, "
          f"scored windows={sa['n_scored_windows']}")
    print(f"New-subject setting A: {sa['new_subject_setting']}")
    print(f"New-subject setting B: {sb['new_subject_setting']}\n")

    stats = {}
    for mode in MODES:
        d = np.array([pb[s][mode] - pa[s][mode] for s in subjects])
        sd = float(d.std(ddof=1))
        se = sd / np.sqrt(n)
        ratio = d.mean() / se if se > 0 else 0.0
        stats[mode] = (float(d.mean()), sd, se, ratio, int((d > 0).sum()), int((d < 0).sum()))
        ma = sa["modes"][mode]["subject_macro_f1"]
        mb = sb["modes"][mode]["subject_macro_f1"]
        print(f"{mode:15s} A {ma['mean']:.3f} (SD {ma['std']:.3f})  ->  B {mb['mean']:.3f} "
              f"(SD {mb['std']:.3f})")
        print(f"{'':15s} paired change {d.mean():+.4f} (SD {sd:.4f}, SE {se:.4f}, "
              f"{ratio:+.2f} SE); improved {stats[mode][4]}/{n}, worse {stats[mode][5]}/{n}")
        print(f"{'':15s} per subject: " +
              ", ".join(f"{s} {pb[s][mode] - pa[s][mode]:+.3f}" for s in subjects))

    new_ratio = stats["new_subject"][3]
    within_ratio = stats["within_subject"][3]
    if new_ratio > 2 and within_ratio >= -2:
        verdict = "ADOPT B: new-subject gain > 2 SE, within-subject not harmed beyond 2 SE"
    elif new_ratio > 2:
        verdict = ("NO automatic adoption: new-subject gain > 2 SE but within-subject drop > 2 SE "
                   "(adopt only with a stated reason)")
    elif new_ratio < -2:
        verdict = "KEEP A: B is measurably worse new-subject (> 2 SE)"
    else:
        verdict = "KEEP A: no measurable new-subject difference (within 2 SE)"
    print(f"\nVerdict under the merge-protocol rule: {verdict}")
    return stats, verdict


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    compare(sys.argv[1], sys.argv[2])
