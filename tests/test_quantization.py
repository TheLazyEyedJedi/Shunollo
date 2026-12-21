import itertools

import numpy as np
import pytest

from shunollo_core.perception.quantization import integer_bounds
from shunollo_core.perception.reference_projection import (
    MAX_EXACT_INT,
    ReferenceScale,
    audiovisual,
)


def invert(reference, x, minimum, maximum):
    result = audiovisual(reference.forward(x))
    hz100 = np.rint(100 * result["pitch_hz"]).astype(np.int64)
    code8 = np.rint(255 * result["brightness"]).astype(np.int64)
    return [
        integer_bounds(
            reference, minimum=minimum, maximum=maximum, pitch_centihz=p, brightness8=b
        )
        for p, b in ((hz100, None), (None, code8), (hz100, code8))
    ]


def test_exhaustive_small_grid_including_negative_values_and_ties():
    x = np.arange(-5000, 5002).reshape(3, -1)
    ref = ReferenceScale(50, 6000)
    (a, b), (c, d), (lo, hi) = invert(ref, x, -5000, 5001)
    assert np.all((lo == np.maximum(a, c)) & (hi == np.minimum(b, d)))
    assert np.all((lo <= x) & (hi >= x))
    # At the reference center exactly 127.5 is midway between 127 and 128.
    for code in (127, 128):
        p, q = integer_bounds(ref, minimum=50, maximum=50, brightness8=code)
        assert p.shape == q.shape == () and p == q == 50
    for i, j in itertools.product(range(3), [0, 1, 2, 200, -1]):
        idx = (i, j)
        # Compare brightness with brute force enumeration, keeping ties.
        brightness = audiovisual(ref.forward(x))["brightness"] * 255
        match = np.abs(brightness - round(brightness[idx])) <= 0.5
        assert (x[match].min(), x[match].max()) == (c[idx], d[idx])


def test_extremes_and_nonunique_cells():
    m = MAX_EXACT_INT
    x = np.array([-m, -m + 1, -10000, -1, 0, 1, 2, 30000, m - 1, m])
    for ref in (
        ReferenceScale(0, 1),
        ReferenceScale(m, 1),
        ReferenceScale(0, m),
        ReferenceScale(-3.5, 17.25),
    ):
        for lo, hi in invert(ref, x, -m, m):
            assert np.all((lo <= x) & (hi >= x))
            assert np.all(np.diff(lo) >= 0) and np.all(np.diff(hi) >= 0)
            assert (lo != hi).any()


@pytest.mark.parametrize(
    "options",
    [
        {},
        {"brightness8": True},
        {"brightness8": -1},
        {"brightness8": [0, 256]},
        {"brightness8": [127.5]},
        {"pitch_centihz": np.nan},
        {"pitch_centihz": 176001},
        {"pitch_centihz": 10999},
        {"pitch_centihz": 44000, "brightness8": 200},
        {"pitch_centihz": [44000], "brightness8": 128},
        {"brightness8": 255},
    ],
)
def test_reject_invalid_or_unreachable_cells(options):
    with pytest.raises(ValueError):
        integer_bounds(ReferenceScale(0, 1), minimum=-2, maximum=2, **options)


def test_explicit_precise_domain():
    for ref, a, b in [
        (ReferenceScale(0, 0.2), 0, 100),
        (ReferenceScale(0, 1), 4, 3),
        (ReferenceScale(0, 1), True, 2),
        (ReferenceScale(0, 1), -5, 2**53),
    ]:
        with pytest.raises(ValueError):
            integer_bounds(ref, minimum=a, maximum=b, brightness8=128)
