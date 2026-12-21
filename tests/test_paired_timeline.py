import json

import pytest

from shunollo_core.perception.paired_timeline import MAX_COUNT, PairedTimeline


def test_exact_and_gaps():
    t = PairedTimeline(10, ((0, 0), None, (0, MAX_COUNT), (MAX_COUNT, MAX_COUNT)))
    assert PairedTimeline.decode(json.loads(json.dumps(t.encode()))) == t
    with pytest.raises(ValueError):
        t.describe(blocks=2, lags=(1,))


@pytest.mark.parametrize(
    "sample", [(True, 1), (-1, 1), (1.0, 2), (MAX_COUNT + 1, 1), (1,), [1, 2]]
)
def test_invalid(sample):
    with pytest.raises(ValueError):
        PairedTimeline(1, (sample,))


@pytest.mark.parametrize(
    "row", [[0, 2, 1], [1, 1, 1], [0, 1, 3], [0, None, 0], [0, True, 1]]
)
def test_corruption(row):
    data = PairedTimeline(1, ((1, 2),)).encode()
    data["rows"][0] = row
    with pytest.raises(ValueError):
        PairedTimeline.decode(data)


def test_time_and_swap():
    series = ((4, 0), (0, 4), (0, 0), (0, 0))

    def features(samples):
        return PairedTimeline(5, samples).describe(blocks=2, lags=(1, 2))

    a = features(series)
    rev = features(series[::-1])
    swap = features(tuple((y, x) for x, y in series))
    assert a["sequence"] == rev["sequence"][::-1] != rev["sequence"]
    assert a["rhythm"] == pytest.approx(rev["rhythm"])
    assert a["direction"][2] == pytest.approx(1)
    assert a["direction"][2] == swap["direction"][3] != a["direction"][3]
    assert features(((0, 0),) * 4)["rhythm"] == [0, 0]


def test_recurrence():
    t = PairedTimeline(10, ((1, 0), (0, 0)) * 4)
    assert t.describe(blocks=4, lags=(1, 2))["rhythm"] == pytest.approx([0, 1])
    for lags in [(), (1, 1), (0,), (8,), (2, 1)]:
        with pytest.raises(ValueError):
            t.describe(blocks=4, lags=lags)
    with pytest.raises(ValueError):
        t.describe(blocks=3, lags=(1,))
