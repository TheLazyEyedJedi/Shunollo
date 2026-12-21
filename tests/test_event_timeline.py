import json
from itertools import combinations
from math import cos, fsum, tau
from random import Random

import pytest

from shunollo_core.perception.event_timeline import MAX_TICK, EventTimeline


def test_lossless_relative_times_and_explicit_gaps():
    t = EventTimeline(50, 80, (0, 0, 8, 12, 79), ((1, 8), (9, 12)))
    obj = json.loads(json.dumps(t.encode()))
    assert obj["deltas"] == [0, 0, 8, 4, 67]
    assert EventTimeline.decode(obj) == t
    obj["gaps"][0][0] = 0
    obj["deltas"].clear()
    assert t.gaps[0] == (1, 8)
    assert t.offsets[1] == 0
    with pytest.raises(ValueError, match="incomplete"):
        t.phase_consistency((5,))


@pytest.mark.parametrize(
    "args",
    [
        (1.0, 8, ()),
        (True, 8, ()),
        (0, 8, ()),
        (MAX_TICK + 1, 8, ()),
        (1, 0, ()),
        (1, 8, [1]),
        (1, 8, (2, 1)),
        (1, 8, (-1,)),
        (1, 8, (8,)),
        (1, 8, (False,)),
        (1, 8, (1.0,)),
        (1, 8, (), [[1, 2]]),
        (1, 8, (), ((1, 2, 3),)),
        (1, 8, (), ((1, 1),)),
        (1, 8, (), ((1, 4), (4, 6))),
        (1, 8, (), ((2, 4), (1, 3))),
        (1, 8, (), ((2, 9),)),
        (1, 8, (4,), ((4, 5),)),
        (1, 8, (4,), ((2, 5),)),
        (1, 8, (2,), ((0, 1), (2, 4))),
    ],
)
def test_strict_input(args):
    with pytest.raises(ValueError):
        EventTimeline(*args)


@pytest.mark.parametrize(
    "change",
    [
        {"version": "v2"},
        {"extra": 0},
        {"deltas": [0, -1]},
        {"deltas": [True]},
        {"deltas": [MAX_TICK - 1, 1]},
        {"deltas": (1,)},
        {"tick_ns": -1},
        {"gaps": [[0]]},
        {"gaps": [(1, 2)]},
        {"gaps": None},
        {"gaps": [[0, MAX_TICK]]},
        {"duration_ticks": 1.0},
    ],
)
def test_invalid_wire_format(change):
    obj = EventTimeline(1, MAX_TICK, (MAX_TICK - 1,)).encode()
    assert EventTimeline.decode(obj).encode() == obj
    with pytest.raises(ValueError):
        EventTimeline.decode({**obj, **change})


def test_time_translation_reflection_and_units_do_not_change_phases():
    ts = (1, 9, 20, 30, 48, 67)
    periods = (4, 10, 20)
    a = EventTimeline(1000, 70, ts).phase_consistency(periods)
    late = tuple(MAX_TICK - 70 + t for t in ts)
    b = EventTimeline(1000, MAX_TICK, late).phase_consistency(periods)
    c = EventTimeline(100, 700, tuple(t * 10 for t in ts)).phase_consistency(
        (40, 100, 200)
    )
    d = EventTimeline(1000, 70, tuple(69 - t for t in reversed(ts))).phase_consistency(
        periods
    )
    assert a == b == c
    assert d == pytest.approx(a, abs=1e-14)


def test_independent_quadratic_pair_control_on_irregular_and_duplicate_times():
    rng = Random(8829)
    for n in range(2, 45):
        times = tuple(sorted(rng.randrange(401) for _ in range(n)))
        timeline = EventTimeline(1, 401, times)
        assert (
            EventTimeline.decode(json.loads(json.dumps(timeline.encode()))) == timeline
        )
        periods = (2, 3, 7, 13, 17, 35, 91, 200)
        for p, v in zip(periods, timeline.phase_consistency(periods), strict=True):
            if times[-1] - times[0] < 3 * p:
                assert v is None
            else:
                direct = fsum(
                    cos(tau * ((b - a) % p) / p) for a, b in combinations(times, 2)
                )
                assert v == pytest.approx(2 * direct / (n * (n - 1)), abs=3e-14)
                assert -1 / (n - 1) <= v <= 1


def test_jitter_dropped_events_harmonics_and_insufficient_span():
    t = EventTimeline(1, 91, (0, 10, 20, 50, 60, 90))
    assert t.phase_consistency((5, 10, 31)) == (1.0, 1.0, None)
    jitter = EventTimeline(1, 91, (0, 11, 18, 50, 61, 90))
    assert 0 < jitter.phase_consistency((10,))[0] < 1.0
    assert EventTimeline(1, 40, (0, 5, 10, 15, 20, 25, 30, 35)).phase_consistency(
        (10,)
    )[0] == pytest.approx(-1 / 7)
    for offsets in ((), (0,), (3, 3), (0, 29)):
        assert EventTimeline(1, 80, offsets).phase_consistency((10,)) == (None,)
    assert EventTimeline(1, 80, (0, 30)).phase_consistency((10,)) == (1.0,)


def test_period_arguments_are_exact_integers():
    t = EventTimeline(1, 10, (0, 9))
    for periods in ([], (), (1,), (2.0,), (2, 2), (5, 4), (False,), (MAX_TICK + 1,)):
        with pytest.raises(ValueError):
            t.phase_consistency(periods)
    for count in (True, 0, -1, 2.0):
        with pytest.raises(ValueError):
            t.phase_consistency((2,), min_cycles=count)
