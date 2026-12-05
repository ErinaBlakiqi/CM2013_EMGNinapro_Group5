"""
SVM - Within-subject evaluation
Ninapro DB1 - Exercise E1

Development subjects: S1-S10
Complementary evaluation of previously tested SVM models.
No additional hyperparameter tuning.
"""

from pathlib import Path

from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, LinearSVC

from emg_ninapro import EMGNinaproTrack
from experiments.model.experiment_rf_within_subject import evaluate_within_subject


DATA_DIR = Path.home() / "cm2013_data" / "train"
CACHE_DIR = Path.home() / "cm2013_data" / "cache"

EXPECTED_SUBJECTS = {f"S{i}" for i in range(1, 11)}


def create_models():

    linear_svm = make_pipeline(
        StandardScaler(),
        LinearSVC(
            C=1.0,
            class_weight="balanced",
            max_iter=10000,
            random_state=0,
        ),
    )

    rbf_svm = make_pipeline(
        StandardScaler(),
        SVC(
            kernel="rbf",
            C=1.0,
            gamma="scale",
            class_weight="balanced",
        ),
    )

    return {
        "Linear SVM": linear_svm,
        "RBF-SVM": rbf_svm,
    }


def main():

    track = EMGNinaproTrack()

    files = sorted(DATA_DIR.rglob("*_E1.mat"))
    found_subjects = [
        p.name.split("_")[0] for p in files
    ]

    if (
        set(found_subjects) != EXPECTED_SUBJECTS
        or len(found_subjects) != 10
    ):
        raise ValueError(
            f"Expected exactly S1-S10, found: {found_subjects}"
        )

    recs = track.load_cached(
        str(DATA_DIR),
        str(CACHE_DIR),
    )

    track.assert_no_holdout(recs)

    if (
        {r.group for r in recs} != EXPECTED_SUBJECTS
        or len(recs) != 10
    ):
        raise ValueError(
            "Loaded recordings do not match S1-S10."
        )

    cfg = {
        "preprocess": "none",
        "select": "none",
        "seed": 0,
    }

    X, y, subjects, repetitions = track._build(
        recs, cfg
    )

    print("=== SVM WITHIN-SUBJECT EVALUATION ===")
    print("Number of subjects:", len(set(subjects)))
    print("Number of windows:", len(y))
    print("Number of features:", X.shape[1])

    models = create_models()
    results = {}

    for name, model in models.items():

        print(f"\n=== {name} ===", flush=True)
        print(model, flush=True)

        report = evaluate_within_subject(
            track,
            X,
            y,
            subjects,
            repetitions,
            model,
            cfg,
        )

        print(report["summary"], flush=True)
        print(
            "Pooled Cohen's kappa:",
            report["cohens_kappa"],
        )

        results[name] = {
            row["group"]: row["macro_f1"]
            for row in report["per_group"]
        }

    print("\n=== PER-SUBJECT COMPARISON ===")
    print("Subject | Linear SVM | RBF-SVM | Difference")

    differences = []

    for subject in sorted(
        results["Linear SVM"],
        key=lambda s: int(s[1:]),
    ):

        linear = results["Linear SVM"][subject]
        rbf = results["RBF-SVM"][subject]
        difference = rbf - linear

        differences.append(difference)

        print(
            f"{subject:7} | "
            f"{linear:.3f} | "
            f"{rbf:.3f} | "
            f"{difference:+.3f}"
        )

    print("\n=== RBF COMPARED WITH LINEAR SVM ===")

    print(
        "Subjects improved:",
        sum(d > 0 for d in differences),
    )

    print(
        "Subjects worsened:",
        sum(d < 0 for d in differences),
    )

    print(
        "Subjects unchanged:",
        sum(d == 0 for d in differences),
    )

    print(
        "Mean difference:",
        f"{sum(differences) / len(differences):+.4f}",
    )


if __name__ == "__main__":
    main()