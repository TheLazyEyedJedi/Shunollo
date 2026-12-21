import math

import numpy as np
import pytest

from shunollo_core.perception.causal_trend import CausalTrend
from shunollo_core.perception.reference_projection import (
    ReferenceScale,
    audiovisual,
    signed_area,
)


def test_frozen_reference_resolution_and_units():
    x = np.array([2, 3, 3, 4, 8, 10, 90000])
    scale = ReferenceScale.fit(x, resolution=0.5)
    assert scale == ReferenceScale(4, 2)
    assert ReferenceScale.fit([0, 0, 0, 3], resolution=1) == ReferenceScale(0, 1)
    z = scale.forward(x)
    np.testing.assert_allclose(z, [math.asinh((v - 4) / 2) for v in x])
    np.testing.assert_allclose(scale.inverse(z), x)
    other = ReferenceScale.fit(1000 * x + 12, resolution=500)
    np.testing.assert_allclose(z, other.forward(1000 * x + 12))
    assert scale.forward(3) == z[1]


@pytest.mark.parametrize("depth", [1, 2, 3])
def test_nested_mask_cannot_become_an_observed_sample(depth):
    data = np.ma.array(np.arange(10), mask=[True] + [False] * 9)
    for layer in range(depth):
        data = [data] if layer % 2 else (data,)
    for f in (
        ReferenceScale(0, 1).forward,
        ReferenceScale(0, 1).inverse,
        audiovisual,
        lambda a: signed_area(a, a),
        lambda a: CausalTrend().estimate(a, period=1),
    ):
        with pytest.raises(ValueError, match="gap"):
            f(data)


def test_plain_batched_arrays_still_work():
    x = [np.array([1, 2]), np.array([3, 4])]
    ref = ReferenceScale(0, 1)
    np.testing.assert_allclose(ref.inverse(ref.forward(x)), x)


def test_cyclic_batches_are_refused_before_stacking():
    x = []
    x.append(x)
    with pytest.raises(ValueError, match="nested"):
        audiovisual(x)


def test_signed_order_limits_and_projection_loss():
    scale = ReferenceScale(0, 1)
    x = np.array([-1e100, -500, -1, 0, 1, 500, 1e100])
    z = scale.forward(x)
    np.testing.assert_allclose(scale.inverse(z), x, rtol=1e-13)
    np.testing.assert_allclose(-z[::-1], z)
    r = audiovisual(z)
    for key in ("brightness", "pitch_hz", "relative_gain"):
        assert (np.diff(r[key]) > 0).all()
    assert (np.diff(r["hue_degrees"]) < 0).all()
    assert not r["at_limit"].any()
    assert r["pitch_hz"][3] == 440
    assert audiovisual(1e20)["at_limit"]
    # Holding raw observations is essential even when no hard clipping occurs.
    lo, hi = audiovisual(scale.forward([100000, 100001]))["brightness"]
    assert lo < hi and round(255 * lo) == round(255 * hi)


@pytest.mark.parametrize(
    "bad",
    [
        [],
        [None],
        [False, 0],
        [1.2, 2**60 + 1],
        [1, np.inf],
        np.nan,
        "3",
        2**53,
        np.ma.array([1, 2], mask=[True, False]),
        [1j],
        True,
    ],
)
def test_reject_before_projection(bad):
    for f in [ReferenceScale(0, 1).forward, ReferenceScale(0, 1).inverse, audiovisual]:
        with pytest.raises(ValueError):
            f(bad)


def test_nonpositive_scales_and_unrepresentable_inputs():
    for f in [
        lambda: ReferenceScale(2, 0),
        lambda: ReferenceScale.fit([0], resolution=-1),
        lambda: ReferenceScale.fit([[0]], resolution=1),
        lambda: audiovisual(1, width=0),
        lambda: ReferenceScale(0, 1).inverse(1e4),
        lambda: ReferenceScale(0, 1e-300).forward(1e308),
        lambda: ReferenceScale(0, 1e300).forward(1e-300),
    ]:
        with pytest.raises(ValueError):
            f()


def test_order_is_oriented_and_translation_invariant():
    a, b = np.array([0, 1, 1]), np.array([0, 0, 1])
    assert signed_area(a, b) == 0.5
    assert signed_area(b, a) == signed_area(a[::-1], b[::-1]) == -0.5
    assert signed_area(a + 15, 2 * b - 1) == 1
    assert signed_area(a, a) == 0
    assert signed_area([0, 0.5, 1, 1], [0, 0, 0, 1]) == 0.5
    np.testing.assert_allclose(signed_area([a, b], [b, a]), [0.5, -0.5])
    with pytest.raises(ValueError):
        signed_area(a, b[:-1])


def test_one_sided_quadratic_recovers_polynomial_with_units():
    t = np.arange(-9, 1) * 0.25
    values = 3 * t * t + 5 * t + 1
    model = CausalTrend()
    a, b, q = model.estimate(values, period=0.25)
    assert a == pytest.approx(1)
    assert b == pytest.approx(5)
    assert q >= 0
    # Independent block-sum calculation in the indexing of the paper.
    weights, target = [], []
    for k in range(1, 5):
        weights.append((1 - (1 - 2 * k / 5) ** 2) ** 2)
        stop = len(values) - k
        target.append(
            (sum(values[stop - 4 : stop - 2]) - sum(values[stop - 2 : stop])) ** 2 / 4
        )
    assert q == pytest.approx(np.average(target, weights=weights))
    # The zero endpoint weight creates a real delay. Test it explicitly.
    values[-1] += 10000
    np.testing.assert_allclose(
        model.estimate(values, period=0.25), (a, b, q), atol=1e-10
    )


def test_batch_and_prefix_and_cadence():
    model = CausalTrend()
    x = np.arange(45, dtype=float) + 1e12
    w = np.lib.stride_tricks.sliding_window_view(x, model.required_samples)
    values = np.stack(model.estimate(w, period=2))
    np.testing.assert_allclose(values[0], x[9:], rtol=0, atol=1e-5)
    np.testing.assert_allclose(values[1], 0.5)
    np.testing.assert_allclose(values[2], 4)
    for i in range(model.required_samples, len(x) + 1):
        np.testing.assert_allclose(
            model.estimate(x[:i], period=2), values[:, i - model.required_samples]
        )
    assert CausalTrend().estimate(np.ones(10), period=2) == (1, 0, 0)


def test_require_valid_windows():
    for f in [
        lambda: CausalTrend(3),
        lambda: CausalTrend(9, 1),
        lambda: CausalTrend(block=True),
        lambda: CausalTrend().estimate([0] * 9, period=1),
        lambda: CausalTrend().estimate([0] * 10, period=0),
        lambda: CausalTrend().estimate([0] * 9 + [None], period=1),
    ]:
        with pytest.raises(ValueError):
            f()
