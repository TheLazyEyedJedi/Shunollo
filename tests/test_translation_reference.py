"""Reference experiments for sampling and reconstruction boundaries."""
from decimal import Decimal, localcontext
from itertools import product
import json
import math
from statistics import pstdev
import sys

import pytest

from shunollo_core.domain_adapter import normalize_value
from shunollo_core.perception.generic_transducer import ScalarTransducer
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


def _scalar_trace(samples, times):
    stream = ScalarTransducer("reference", window_size=3, value_scale=1, flux_scale=1)
    clipped = [max(-1, min(1, x)) for x in samples]
    outputs = []
    for i, (value, time) in enumerate(zip(samples, times, strict=True)):
        signal = stream.ingest(value, timestamp=time)
        meta = signal.metadata
        assert (meta["raw_value"], signal.timestamp.timestamp()) == (value, time)
        assert meta["normalization"]["clipped_samples"] == sum(
            abs(x) > 1 for x in samples[: i + 1]
        )
        rms = math.sqrt(math.fsum(x * x for x in clipped[: i + 1]) / (i + 1))
        assert signal.energy == pytest.approx(rms, abs=1e-12)
        if i:
            assert signal.frequency == pytest.approx(i / (time - times[0]))
            rate = abs(clipped[i] - clipped[i - 1]) / (time - times[i - 1])
            assert meta["physics"]["absolute_derivative"] == pytest.approx(rate)
        outputs.append((meta["sound"], meta["light"]))
    intervals = [b - a for a, b in zip(times, times[1:])]
    assert meta["physics"]["jitter_seconds"] == pytest.approx(pstdev(intervals))
    return outputs


def test_scalar_parameters_lose_sign_and_clipped_magnitude():
    # Compare parameters only. No inference about rendering or perception.
    traces = {}
    for samples in product((-2, -1, -0.5, 0, 0.5, 1, 2), repeat=3):
        regular = _scalar_trace(samples, (0, 0.125, 0.25))
        irregular = _scalar_trace(samples, (0, 0.0625, 0.25))
        assert regular[-1] != irregular[-1], samples
        traces[samples] = json.dumps(regular, sort_keys=True, allow_nan=False)

    assert traces[(-1, -1, -1)] == traces[(1, 1, 1)]
    assert traces[(1, 1, 1)] != traces[(0, 0, 0)]
    for samples, trace in traces.items():
        bounded = tuple(max(-1, min(1, x)) for x in samples)
        assert trace == traces[bounded], samples


@pytest.mark.parametrize(
    "scheme,inverse",
    [
        ("unipolar", lambda y: 1 + 99 * y),
        ("bipolar", lambda y: 50.5 + 49.5 * y),
        ("log", lambda y: 100**y),
        ("unbounded", lambda y: 50.5 + 24.75 * math.atanh(2 * y - 1)),
    ],
)
def test_normalization_inverse_on_positive_interval(scheme, inverse):
    values = [1 + 99 * i / 1000 for i in range(1001)]
    mapped = [normalize_value(x, 1, 100, scheme) for x in values]
    assert all(a < b for a, b in zip(mapped, mapped[1:]))
    assert [inverse(y) for y in mapped] == pytest.approx(values, abs=1e-10)
