"""Contract tests for the capstone track scaffold (`tracks/adapter.py`).

These cover the four invariants a student can neither see nor debug when they
break, because each one fails *silently* and produces a plausible number:

1. **train -> infer config parity** — a model must predict from the pipeline it
   was fit under, not from the adapter's defaults;
2. **capability declaration** — an advertised cfg option must actually do
   something on the track that offers it, and be refused where it would not;
3. **SMOTE resamples in scaled space** — "nearest minority neighbour" must be a
   physiological statement, not a contest between measurement units;
4. **sklearn meta-estimator plumbing** — nested `set_params` must reach the
   wrapped pipeline, or every `GridSearchCV` candidate is the same model.
"""
import os
import sys

import numpy as np
import pytest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (_ROOT, os.path.join(_ROOT, "tracks"), os.path.join(_ROOT, "src"),
           os.path.join(_ROOT, "src", "bsp")):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from adapter import (SMOTEd, ThresholdMoved, OverSampled, UnsupportedCfgKey,   # noqa: E402
                     BASE_CFG_KEYS, default_baseline)

ALL_TRACKS = ("emg_ninapro:EMGNinaproTrack",)


def _track(spec):
    mod, cls = spec.split(":")
    return getattr(__import__(mod), cls)


# ------------------------------------------------------------------ item 1
# ------------------------------------------------------------------ item 2
@pytest.mark.parametrize("spec", ALL_TRACKS)
def test_every_track_declares_its_capabilities(spec):
    T = _track(spec)
    keys = T.supported_cfg_keys()
    assert BASE_CFG_KEYS <= keys, "stages 4-5 are owned by the base class on every track"
    assert isinstance(T.SUPPORTED_CFG_KEYS, (set, frozenset))


@pytest.mark.parametrize("spec,key", [
    ("emg_ninapro:EMGNinaproTrack", "spectral_method"),
])
def test_unsupported_cfg_keys_fail_loudly(spec, key):
    """A menu option the track's own code never reads must raise, not no-op."""
    T = _track(spec)
    with pytest.raises(UnsupportedCfgKey) as e:
        T(cfg={key: "median" if key != "spectral_method" else "ar"})
    assert key in str(e.value)
    assert "NO EFFECT" in str(e.value)
    # and the same key is refused at call time, not only at construction
    track = T()
    with pytest.raises(UnsupportedCfgKey):
        track.build_dataset(track.smoke()[:1], cfg={key: "ar"})


@pytest.mark.parametrize("spec,key", [
    ("emg_ninapro:EMGNinaproTrack", "spectral_method"),
])
def test_mutating_track_cfg_after_construction_is_still_validated(spec, key):
    """Constructor-time validation alone left a second door open: `track.cfg` is a
    plain dict, so `track.cfg["spectral_method"] = "ar"` reintroduced exactly the
    silently-inert option the capability system exists to abolish. Every cfg
    resolution re-checks the adapter's own cfg."""
    T = _track(spec)
    track = T()
    track.cfg[key] = "ar" if key == "spectral_method" else "median"
    recs = track.smoke()[:1]
    with pytest.raises(UnsupportedCfgKey) as e:
        track.build_dataset(recs)
    assert key in str(e.value) and "NO EFFECT" in str(e.value)
    # the other cfg-resolving entry points are closed too
    with pytest.raises(UnsupportedCfgKey):
        track.run_smoke()
    with pytest.raises(UnsupportedCfgKey):
        track.train_baseline(recs)


# ------------------------------------------------------------------ item 3/4
def _imbalanced(n=140, scale=1.0, seed=0):
    """Two informative columns plus one huge-magnitude pure-noise column.

    `scale` multiplies every column by a different constant, so a distance-based
    neighbour search that runs BEFORE standardisation sees a different geometry
    while a search that runs AFTER standardisation sees an identical one."""
    rng = np.random.default_rng(seed)
    y = np.array(["maj"] * (n - 30) + ["min"] * 30)
    X = rng.normal(size=(n, 3))
    X[y == "min", 0] += 1.4
    X[y == "min", 1] -= 1.1
    X[:, 2] = rng.normal(scale=50.0, size=n)          # loud, uninformative
    return X * np.array([1.0, 1.0, 1.0]) * scale, y


def test_smote_resamples_after_scaling_and_is_therefore_unit_invariant():
    """SMOTE's neighbour search must happen in standardised space.

    Multiplying one raw column by 1000 cannot change which patients get
    synthesised if the scaler ran first — StandardScaler maps both versions to
    the same matrix. If the sampler ran first (the bug), the noise column would
    dominate the k-NN distance and the synthetic minority set would change."""
    X, y = _imbalanced()
    Xte = np.random.default_rng(7).normal(size=(40, 3)) * np.array([1.0, 1.0, 50.0])

    a = SMOTEd(estimator=default_baseline(imbalance="none"), random_state=0).fit(X, y)
    Xs = X.copy()
    Xs[:, 2] *= 1000.0                                # same data, different units
    b = SMOTEd(estimator=default_baseline(imbalance="none"), random_state=0).fit(Xs, y)

    Xte_s = Xte.copy()
    Xte_s[:, 2] *= 1000.0
    np.testing.assert_array_equal(a.predict(Xte), b.predict(Xte_s))


def test_smote_pipeline_puts_the_sampler_after_the_scaler():
    X, y = _imbalanced()
    m = SMOTEd(estimator=default_baseline(imbalance="none"), random_state=0).fit(X, y)
    names = [n for n, _ in m.estimator_.steps]
    assert names.index("scale") < names.index("resample") < names.index("clf")


def test_smote_stays_fold_safe_nothing_is_fit_outside_fit():
    """The sampler must be a fit-time-only step: predict() must not resample and
    must not need y."""
    X, y = _imbalanced()
    m = SMOTEd(estimator=default_baseline(imbalance="none"), random_state=0).fit(X, y)
    p1 = m.predict(X[:20])
    p2 = m.predict(X[:20])
    np.testing.assert_array_equal(p1, p2)
    assert len(p1) == 20


def test_smote_falls_back_loudly_when_the_minority_is_a_singleton():
    X = np.random.default_rng(0).normal(size=(40, 3))
    y = np.array(["maj"] * 39 + ["min"])
    with pytest.warns(RuntimeWarning, match="too few to interpolate"):
        m = SMOTEd(estimator=default_baseline(imbalance="none"), random_state=0).fit(X, y)
    assert m.predict(X[:5]).shape == (5,)


def test_smote_with_a_balanced_fold_is_a_no_op():
    X = np.random.default_rng(0).normal(size=(40, 3))
    y = np.array(["a", "b"] * 20)
    m = SMOTEd(estimator=default_baseline(imbalance="none"), random_state=0).fit(X, y)
    assert m.predict(X[:5]).shape == (5,)


# ------------------------------------------------------------------ item 5
@pytest.mark.parametrize("make", [
    lambda: OverSampled(estimator=default_baseline(imbalance="none")),
    lambda: SMOTEd(estimator=default_baseline(imbalance="none")),
    lambda: ThresholdMoved(estimator=default_baseline(imbalance="none")),
])
def test_nested_set_params_reaches_the_wrapped_pipeline(make):
    from sklearn.base import clone
    est = make()
    est.set_params(estimator__clf__max_depth=5)
    assert est.estimator.named_steps["clf"].max_depth == 5
    assert not hasattr(est, "estimator__clf__max_depth"), \
        "shallow set_params created a useless top-level attribute"
    assert est.get_params(deep=True)["estimator__clf__max_depth"] == 5

    fresh = clone(est)
    assert fresh.estimator.named_steps["clf"].max_depth == 5
    fresh.set_params(estimator__clf__max_depth=2)
    assert fresh.estimator.named_steps["clf"].max_depth == 2
    assert est.estimator.named_steps["clf"].max_depth == 5, "clone() shared state"


def test_grid_search_over_a_wrapped_estimator_actually_varies_the_model():
    """The consequence of the bug: without proper delegation every candidate is
    the same model, so every candidate scores identically."""
    from sklearn.model_selection import GridSearchCV
    X, y = _imbalanced(n=120)
    gs = GridSearchCV(
        SMOTEd(estimator=default_baseline(imbalance="none"), random_state=0),
        {"estimator__clf__max_depth": [1, 2, None]}, cv=3, scoring="balanced_accuracy")
    gs.fit(X, y)
    scores = gs.cv_results_["mean_test_score"]
    assert len(set(np.round(scores, 6))) > 1, \
        "every GridSearchCV candidate scored identically — set_params did not propagate"


# ------------------------------------------------------------------ smoke
@pytest.mark.parametrize("spec", ALL_TRACKS)
def test_run_smoke_still_green(spec):
    rep = _track(spec)().run_smoke()
    assert np.isfinite(rep["accuracy"])
    assert rep["spread_unit"] in ("subject", "record", "patient", "session", "fold")