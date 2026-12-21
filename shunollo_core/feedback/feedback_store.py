"""Explicit JSONL feedback export. The host owns the file and its retention."""

from datetime import datetime, timezone
import json
from pathlib import Path


def save_feedback(feedback: dict, *, path: str | Path) -> None:
    """Append a single JSON record to a host-selected file in an existing directory."""
    record = dict(feedback)
    record.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
    line = json.dumps(record, allow_nan=False)
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(line + "\n")
