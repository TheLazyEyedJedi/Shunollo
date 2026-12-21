import json
from itertools import product

import pytest

from shunollo_core.perception.paired_timeline import (
    MAX_COUNT,
    MAX_PERIOD_NS,
    PORTABLE_VERSION,
    VERSION,
    PairedTimeline,
)


def relay(value):
    # Emulate a reader with only binary64 numbers, followed by integer JSON.
    return json.loads(json.dumps(value), parse_int=lambda x: int(float(x)))


def test_portable_keeps_odd_totals_explicit_gaps_and_long_periods():
    m = MAX_COUNT
    cases = (0, 1, 2**52 - 1, 2**52, m - 2, m - 1, m)
    for period, a, b in product((1, m, m + 2, MAX_PERIOD_NS), cases, cases):
        original = PairedTimeline(period, ((a, b), None, (b, a), (0, 0)))
        payload = original.encode_portable()
        assert payload == {"version": PORTABLE_VERSION, "period_ns": str(period),
                           "samples": [[a, b], None, [b, a], [0, 0]]}
        assert PairedTimeline.decode(relay(payload)) == original
        assert PairedTimeline.decode(json.loads(json.dumps(original.encode()))) == original


def test_v1_still_requires_exact_integers():
    original = PairedTimeline(1, ((MAX_COUNT, 2),))
    assert original.encode()["version"] == VERSION
    with pytest.raises(ValueError):
        PairedTimeline.decode(relay(original.encode()))
    large = PairedTimeline(MAX_PERIOD_NS + 1, ((0, 1), None))
    assert PairedTimeline.decode(large.encode()) == large
    with pytest.raises(ValueError):
        large.encode_portable()


@pytest.mark.parametrize("bad", [0, 1, True, None, "", "0", "01", "1.0", "1\n", "+1", "-1",
                                "١", "1e4", "1" * 21, str(MAX_PERIOD_NS + 1)])
def test_reject_invalid_period(bad):
    data = PairedTimeline(1, ((1, 2),)).encode_portable()
    with pytest.raises(ValueError):
        PairedTimeline.decode({**data, "period_ns": bad})


@pytest.mark.parametrize("bad", [None, [], [True], [[None, None]], [[1]], [[1, 2, 3]], [(1, 2)],
                                [[1.0, 0]], [[True, 1]], [[0, -1]], [[MAX_COUNT + 1, 0]], [["2", 0]]])
def test_reject_invalid_portable_sample(bad):
    with pytest.raises(ValueError):
        PairedTimeline.decode({"version": PORTABLE_VERSION, "period_ns": "1", "samples": bad})


def test_versions_are_distinct():
    data = PairedTimeline(1, ((0, 0), None)).encode_portable()
    for malformed in (dict(data, rows=[]), dict(data, version=VERSION), dict(data, version="v3")):
        with pytest.raises(ValueError):
            PairedTimeline.decode(malformed)
