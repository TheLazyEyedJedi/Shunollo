"""Compare four JSON representations after a JavaScript parse/stringify cycle.

Run against an installed development wheel with Python and Node.js.
The boundary grid is deliberately adversarial, not a sample of real signals.
"""
import json
import subprocess
from collections import Counter
from itertools import product

from shunollo_core.perception.paired_timeline import MAX_COUNT, PairedTimeline


def relay(objects):
    raw = json.dumps(objects, separators=(",", ":")).encode("ascii")
    script = (
        "const buf = require('node:fs').readFileSync(0, 'utf8');"
        "process.stdout.write(JSON.stringify(JSON.parse(buf)));"
    )
    reply = subprocess.check_output(["node", "-e", script], input=raw, timeout=30)
    return json.loads(reply), len(raw)


def grid():
    m = MAX_COUNT
    counts = (0, 1, 2, 3, 2**52 - 1, 2**52, 2**52 + 1, m - 3, m - 2, m - 1, m)
    periods = (1, 10**9, m, m + 2, 2**64 - 1)
    for period, a, b in product(periods, counts, counts):
        yield PairedTimeline(period, ((a, b), None, (b, a), (0, 0)))


def direct(payload):
    period, rows = payload
    return PairedTimeline(int(period), tuple(None if v is None else tuple(v) for v in rows))


def compare(inputs, encode, decode):
    replies, nbytes = relay([encode(t) for t in inputs])
    counts = Counter()
    for source, data in zip(inputs, replies, strict=True):
        try:
            recovered = decode(data)
        except (TypeError, ValueError):
            counts["rejected"] += 1
        else:
            counts["exact" if recovered == source else "changed"] += 1
    return {"bytes": nbytes, "exact": counts["exact"], "changed": counts["changed"],
            "rejected": counts["rejected"]}


def main():
    inputs = list(grid())
    arms = {
        "integer_rows_v1": (PairedTimeline.encode, PairedTimeline.decode),
        "direct_numeric": (lambda t: [t.period_ns, t.samples], direct),
        "direct_text_period": (lambda t: [str(t.period_ns), t.samples], direct),
        "portable_v2": (PairedTimeline.encode_portable, PairedTimeline.decode),
    }
    result = {key: compare(inputs, *codec) for key, codec in arms.items()}
    print(json.dumps(result, indent=2, sort_keys=True))
    if any(result[k]["exact"] != len(inputs) for k in ("direct_text_period", "portable_v2")):
        raise SystemExit("portable round trip failed")


if __name__ == "__main__":
    main()
