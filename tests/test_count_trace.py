import json
import math
from itertools import product

import pytest

from shunollo_core.perception.count_trace import UINT64_MAX, CountTrace


def test_missing_idle_and_multiple_peaks_are_distinct():
    for samples in product((None, 0, 4, 7), repeat=5):
        x = CountTrace(250_000_000, samples)
        values = [n for n in samples if n is not None]
        largest = max(values, default=None)
        y = CountTrace.decode(json.loads(json.dumps(x.encode()), parse_int=float))
        assert y == x
        d = y.summary()
        assert d["current"] == (None if samples[-1] is None else str(samples[-1]))
        assert d["missing_bins"] == samples.count(None)
        assert d["observed_bins"] == len(values)
        assert d["observed_sum"] == (str(sum(values)) if values else None)
        assert d["observed_max"] == (None if largest is None else str(largest))
        assert d["positive_peak_offsets_ns"] == [
            str(i * 250_000_000) for i, v in enumerate(samples) if v and v == largest
        ]
        assert y.log_coordinates() == tuple(
            None if v is None else math.log1p(v) for v in samples
        )


def test_log_collision_preserves_raw_maximum_and_arbitrary_precision_total():
    m = UINT64_MAX
    x = CountTrace(m, (m - 1, None, m, m - 1, m))
    logged = x.log_coordinates()
    assert logged[0] == logged[2] and logged[1] is None
    assert CountTrace.decode(json.loads(json.dumps(x.encode()), parse_int=float)) == x
    assert x.summary()["positive_peak_offsets_ns"] == [str(2 * m), str(4 * m)]
    assert x.summary()["observed_sum"] == str(4 * m - 2)
    assert x.encode()["counts"][:3] == [str(m - 1), None, str(m)]


@pytest.mark.parametrize(
    ("period", "samples"),
    [
        (True, (1,)),
        (0, (1,)),
        (UINT64_MAX + 1, (2,)),
        (1, ()),
        (1, [2]),
        (1, (-1,)),
        (1, (True,)),
        (1, (1.0,)),
        (1, (2**64,)),
        (1, ("4",)),
    ],
)
def test_reject_ambiguous_counts(period, samples):
    with pytest.raises(ValueError):
        CountTrace(period, samples)


@pytest.mark.parametrize(
    "v",
    [
        True,
        2,
        -2,
        1.5,
        "3.0",
        "٠",
        " 1",
        "01",
        "+1",
        "-1",
        str(UINT64_MAX + 1),
        "0" * 60,
    ],
)
def test_wire_rejects_coercion_and_noncanonical_values(v):
    d = CountTrace(1, (0,)).encode()
    with pytest.raises(ValueError):
        CountTrace.decode({**d, "counts": [v]})
    with pytest.raises(ValueError):
        CountTrace.decode({**d, "period_ns": v})


def test_wire_schema_is_explicit():
    d = CountTrace(1, (None,)).encode()
    for bad in (
        {},
        None,
        [1],
        {**d, "version": "other"},
        {**d, "extra": True},
        {**d, "counts": ("1",)},
    ):
        with pytest.raises(ValueError):
            CountTrace.decode(bad)
