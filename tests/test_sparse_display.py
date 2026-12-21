import math

import numpy as np
import pytest

from shunollo_core.perception.reference_projection import ReferenceScale
from shunollo_core.perception.sparse_display import (
    fit_magnitudes,
    midpoint,
    positive_codes,
    project,
)


def test_conditional_reference_and_activity_are_distinct():
    x = np.array([0] * 100 + [10, 20, 30])
    ref = fit_magnitudes(x, resolution=1)
    assert ref == ReferenceScale(20, 10) == fit_magnitudes([10, 20, 30], resolution=1)
    assert ReferenceScale.fit(x, resolution=1) == ReferenceScale(0, 1)
    p = project(x, ref)
    assert np.array_equal(p["active"], x > 0)
    for field in ("pitch_hz", "brightness8", "relative_gain"):
        assert np.all(p[field][x == 0] == 0) and np.all(p[field][x > 0] > 0)
    np.testing.assert_array_equal(np.rint(ref.inverse(p["coordinate"])), x)
    assert p["brightness8"][-2] == 128 and p["pitch_hz"][-2] == 440
    assert midpoint(128, ref) == 20 and midpoint(0, ref) == 0
    assert project(0, ref)["brightness8"] == 0
    assert fit_magnitudes([0, 0, 1], resolution=3) == ReferenceScale(1, 3)


def test_centers_and_endpoints():
    c = np.arange(1, 256)
    unit = (c - 0.5) / 255
    np.testing.assert_array_equal(positive_codes(unit, np.ones_like(c, dtype=bool)), c)
    assert positive_codes(0, True) == 1 and positive_codes(1, True) == 255
    ref = ReferenceScale(12, 7)
    values = [12 + 7 * math.sinh(3 * q / math.sqrt(1 - q * q)) for q in (2 * unit - 1)]
    np.testing.assert_allclose(midpoint(c, ref), values, rtol=1e-13, atol=1e-12)
    assert np.all(np.diff(midpoint(c, ref)) > 0)


def test_nested_mask_cannot_activate_an_unobserved_value():
    unit = np.array([[0.8, 0.3]])
    hidden = np.ma.array([True, False], mask=[True, False])
    with pytest.raises(ValueError, match="gap|mask"):
        positive_codes(unit, [hidden])
    np.testing.assert_array_equal(positive_codes(unit, [hidden.data]), [[205, 0]])


@pytest.mark.parametrize(
    "x", [[0, 0], [1, -3], [np.nan], [[4]], [], [None], [True], [0, 2**53]]
)
def test_undefined_reference(x):
    with pytest.raises(ValueError):
        fit_magnitudes(x, resolution=1)


def test_preserve_gaps_and_refuse_invalid_codes():
    ref = ReferenceScale(20, 1)
    for operation in (
        lambda: project([-1, 0], ref),
        lambda: project([0, None], ref),
        lambda: project(np.ma.array([1, 2], mask=[1, 0]), ref),
        lambda: positive_codes(1.2, True),
        lambda: positive_codes([0.2, 0.3], [True]),
        lambda: positive_codes([0.2], [1]),
        lambda: positive_codes([0.2], np.ma.array([True], mask=[True])),
        lambda: midpoint([-0.1], ref),
        lambda: midpoint(256, ref),
        lambda: midpoint(1.5, ref),
    ):
        with pytest.raises(ValueError):
            operation()
