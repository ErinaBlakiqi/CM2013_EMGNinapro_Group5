"""
Random Forest - Within-subject evaluation
Ninapro DB1 - Exercise E1

Development subjects: S1-S10
Complementary evaluation of previously tested RF models.
No additional hyperparameter tuning.
"""

from pathlib import Path
from sklearn.base import clone
from sklearn.model_selection import GroupKFold

from emg_ninapro import EMGNinaproTrack
from adapter import default_baseline


DATA_DIR = Path.home() / "cm2013_data" / "train"
CACHE_DIR = Path.home() / "cm2013_data" / "cache"

EXPECTED_SUBJECTS = {f"S{i}" for i in range(1, 11)}


def create_models():

    baseline = default_baseline(
        seed=0,
        imbalance="balanced",
    )

    tuned_rf = default_baseline(
        seed=0,
        imbalance="balanced",
    )

    tuned_rf.set_params(
        clf__min_samples_leaf=10,
        clf__max_depth=10,
        clf__max_features="log2",
    )

    return {
        "Original RF": baseline,
        "Tuned RF": tuned_rf,
    }


def evaluate_within_subject(
    track, X, y, subjects, repetitions, model, cfg
):

    yt, yp, gg, ff = [], [], [], []
    k = 0

    for subject in sorted(
        set(subjects.tolist()),
        key=lambda s: int(s[1:]),
    ):

        print(f"Evaluating {subject}...", flush=True)

        mask = subjects == subject

        Xs = X[mask]
        ys = y[mask]
        rs = repetitions[mask]

        n_rep = len(set(rs.tolist()))

        if n_rep < 2 or len(set(ys.tolist())) < 2:
            raise ValueError(
                f"Insufficient data for {subject}"
            )

        cv = GroupKFold(n_splits=min(5, n_rep))

        for tr, te in cv.split(Xs, ys, rs):

            # Verify that repetitions do not overlap.
            assert not (
                set(rs[tr]) & set(rs[te])
            )

            # Feature selection fitted inside training fold.
            sel = track.select_features(
                Xs[tr], ys[tr], cfg
            )

            # Train a fresh classifier in every fold.
            clf = clone(model)

            clf.fit(
                sel.transform(Xs[tr]),
                ys[tr],
            )

            predictions = clf.predict(
                sel.transform(Xs[te])
            )

            yp.extend(predictions)
            yt.extend(ys[te])

            gg.extend([subject] * len(te))
            ff.extend([k] * len(te))

            k += 1

    return track._make_report(
        yt,
        yp,
        groups=gg,
        folds=ff,
        split_unit="repetition (within subject)",
        n_groups=len(set(subjects.tolist())),
        group_unit="subject",
    )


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
            f"Expected S1-S10, found: {found_subjects}"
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

    print("=== RF WITHIN-SUBJECT EVALUATION ===")
    print("Number of subjects:", len(set(subjects)))
    print("Number of windows:", len(y))
    print("Number of features:", X.shape[1])

    models = create_models()
    results = {}

    for name, model in models.items():

        print(f"\n=== {name} ===", flush=True)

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
        print("Pooled Cohen's kappa:", report["cohens_kappa"])

        results[name] = {
            row["group"]: row["macro_f1"]
            for row in report["per_group"]
        }

    print("\n=== PER-SUBJECT COMPARISON ===")
    print("Subject | Original RF | Tuned RF | Difference")

    differences = []

    for subject in sorted(
        results["Original RF"],
        key=lambda s: int(s[1:]),
    ):

        original = results["Original RF"][subject]
        tuned = results["Tuned RF"][subject]
        difference = tuned - original

        differences.append(difference)

        print(
            f"{subject:7} | "
            f"{original:.3f} | "
            f"{tuned:.3f} | "
            f"{difference:+.3f}"
        )

    print("\n=== SUMMARY ===")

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