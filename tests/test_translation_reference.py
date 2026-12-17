"""Reference experiments for sampling and reconstruction boundaries."""
from decimal import Decimal, localcontext
import math
import sys

import pytest

from shunollo_core.physics.mechanics import VestibularDynamics
from shunollo_core.perception.count_image import decode_counts, encode_counts


@pytest.mark.parametrize("gap", [0.1, 1, 20, 37, 40, 100, 700, 745, 800, 1400])
def test_decay_against_decimal(gap):
    engine = VestibularDynamics(time_constant=1)
    initial = engine.integrate_elapsed(1e300, dt=1)
    with localcontext() as ctx:
        ctx.prec = 80
        expected = float(Decimal(initial) * Decimal(-gap).exp())
    observed = engine.integrate_elapsed(0, dt=gap)
    assert math.isclose(observed, expected, rel_tol=5e-14, abs_tol=0)


def test_piecewise_hold_partition_and_legacy_cadence():
    tau = -0.25 / math.log(0.85)
    legacy = VestibularDynamics(damping=0.85)
    single = VestibularDynamics(time_constant=tau)
    split = VestibularDynamics(time_constant=tau)
    for sample in [3, 0, -9, 4, 0, 100, -100]:
        target = legacy.integrate_acceleration(sample)
        assert single.integrate_elapsed(sample, dt=0.25) == pytest.approx(target)
        for interval in [0.1, 0.02, 0.13]:
            value = split.integrate_elapsed(sample, dt=interval)
        assert value == pytest.approx(target)


def test_extreme_values_are_bounded_and_invalid_updates_are_atomic():
    maximum = sys.float_info.max
    engine = VestibularDynamics(time_constant=1)
    for sample in [maximum, maximum, -maximum, maximum]:
        assert abs(engine.integrate_elapsed(sample, dt=40)) <= maximum
    before = engine._velocity, list(engine._history)
    with pytest.raises(ValueError):
        engine.integrate_elapsed(10**500, dt=1)
    assert before == (engine._velocity, engine._history)


def test_small_ratio_large_sample():
    engine = VestibularDynamics(time_constant=1e200)
    assert math.isclose(engine.integrate_elapsed(1e200, dt=1e-200), 1e-200)


def test_every_unsigned_count_roundtrips_in_order():
    for start in range(0, 65536, 4096):
        counts = list(range(start, start + 4096))
        raw = encode_counts(counts)
        assert raw[24:26] == bytes([16, 0])  # PNG grayscale, 16 bits
        assert decode_counts(raw, expected_bins=len(counts)) == counts
