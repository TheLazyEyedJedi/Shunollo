"""Release checks for explicit host state and quiet module imports."""

import json
import math
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock

import pytest


def test_build_prompt_uses_only_explicit_role_and_memory():
    from shunollo_core.agents.prompt_builder import PromptBuilder
    from shunollo_core.memory.base import AbstractMemory

    host = Mock(spec=AbstractMemory)
    host.get_weight.return_value = 0.25
    lens = PromptBuilder()
    lens.role = "Observer"
    text = lens._build_prompt(memory=host, base_prompt="Report the observation.")
    assert text == "Report the observation. [tone:cautious] (weight=0.25)"
    host.get_weight.assert_called_once_with("observer")
    for invalid in (math.inf, math.nan, False, "0.5", None):
        host.get_weight.return_value = invalid
        with pytest.raises(ValueError):
            lens._build_prompt(memory=host)


def test_manual_feedback_respects_scope_neutrality_and_invalid_values():
    from shunollo_core.feedback.feedback_tracker import handle_manual_feedback
    from shunollo_core.perception.meta_gene_layer import TraitMemory

    left, right = TraitMemory(), TraitMemory()
    for score in (1, 1, -1, 0):
        handle_manual_feedback("a", score, traits=("blue", "low"), memory=left)
    assert left.trait_profile("a") == {"blue": 1, "low": 1}
    assert right.trait_profile("a") == {}
    with pytest.raises(ValueError):
        handle_manual_feedback("a", 2, traits=("blue",), memory=left)
    assert left.trait_profile("a") == {"blue": 1, "low": 1}


def test_feedback_writer_requires_a_host_path_and_preserves_input(tmp_path):
    from shunollo_core.feedback.feedback_store import save_feedback

    dest = tmp_path / "notes.jsonl"
    sample = {"value": 0}
    save_feedback(sample, path=dest)
    save_feedback({"value": None}, path=dest)
    rows = [json.loads(r) for r in dest.read_text(encoding="utf-8").splitlines()]
    assert [r["value"] for r in rows] == [0, None]
    assert all(r["timestamp"].endswith("+00:00") for r in rows)
    assert sample == {"value": 0}
    with pytest.raises(ValueError):
        save_feedback({"value": math.nan}, path=dest)
    assert len(dest.read_text(encoding="utf-8").splitlines()) == 2


def test_snapshot_is_explicit_and_bad_input_preserves_memory(tmp_path, monkeypatch):
    from collections import defaultdict
    from shunollo_core.perception import percept_genome as genome

    weights = defaultdict(dict, {"agent": {"x": 1.25}})
    monkeypatch.setattr(genome, "_weights", weights)
    dest = tmp_path / "weights.json"
    genome.flush_to_disk(path=dest)
    weights.clear()
    genome.load_from_disk(path=dest)
    assert genome.get_weight("agent", "x") == 1.25
    for bad in ('{"b": {"x": true}}', '{"a": {"x": NaN}}', '{"a":{"x":5.1}}', "null", '{"b":1}'):
        dest.write_text(bad, encoding="utf-8")
        with pytest.raises(ValueError):
            genome.load_from_disk(path=dest)
        assert weights == {"agent": {"x": 1.25}}


def test_imports_leave_an_empty_directory_untouched(tmp_path):
    # Isolated subprocess with the checkout selected explicitly for this source test.
    root = Path(__file__).resolve().parents[1]
    program = """
import sys, threading
active = set(threading.enumerate())
sys.path.insert(0, sys.argv[1])
from shunollo_core.perception import codon_memory, nervous_system
from shunollo_core.memory.hippocampus import Hippocampus
Hippocampus()
assert set(threading.enumerate()) == active
"""
    result = subprocess.run([sys.executable, "-I", "-B", "-c", program, str(root)],
                            check=True, cwd=tmp_path, capture_output=True, timeout=30)
    assert result.stdout == b""
    assert list(tmp_path.iterdir()) == []


def test_store_creates_parent_only_on_explicit_write(tmp_path):
    from shunollo_core.memory.hippocampus import Hippocampus
    from shunollo_core.models import ShunolloSignal

    store = Hippocampus()
    store.storage_path = tmp_path / "new" / "episodes.jsonl"
    assert list(store.dream()) == []
    assert not store.storage_path.parent.exists()
    store.remember(ShunolloSignal(energy=0.25))
    record = json.loads(store.storage_path.read_text(encoding="utf-8"))
    assert record["energy"] == pytest.approx(0.25)


def test_missing_export_paths_never_write_defaults(tmp_path, monkeypatch):
    from shunollo_core.feedback.feedback_store import save_feedback
    from shunollo_core.perception import percept_genome as genome

    monkeypatch.chdir(tmp_path)
    with pytest.raises(TypeError):
        save_feedback({"value": 0})
    with pytest.raises(TypeError):
        genome.flush_to_disk()
    with pytest.raises(TypeError):
        genome.load_from_disk()
    assert not list(tmp_path.iterdir())


def test_concurrent_first_dispatch_uses_one_worker():
    from concurrent.futures import ThreadPoolExecutor
    import threading
    from shunollo_core.perception.nervous_system import NervousSystemEngine

    engine = NervousSystemEngine()
    assert engine._thread is None
    arrived = threading.Event()
    seen = []

    def receive(key, data):
        seen.append((key, data, threading.get_ident()))
        if len(seen) == 16:
            engine._shutdown = True
            arrived.set()

    engine._process_event = receive
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda i: engine.dispatch(str(i), {"value": i}), range(16)))
    assert arrived.wait(5)
    engine._thread.join(5)
    assert not engine._thread.is_alive()
    assert sorted((int(k), row["value"]) for k, row, _ in seen) == [(i, i) for i in range(16)]
    assert {tid for _, _, tid in seen} == {engine._thread.ident}


def test_accepted_signal_starts_the_worker(monkeypatch):
    import threading
    from shunollo_core.models import ShunolloSignal
    from shunollo_core.perception.nervous_system import NervousSystemEngine
    from shunollo_core.subcortex.ras import ras

    engine = NervousSystemEngine()
    received = threading.Event()
    monkeypatch.setattr(engine, "_worker_loop", received.set)
    signal = ShunolloSignal(energy=0.25)
    monkeypatch.setattr(ras, "filter", lambda value: (False, "below threshold"))
    engine.publish_event(signal)
    assert engine._thread is None
    monkeypatch.setattr(ras, "filter", lambda value: (True, "accepted"))
    engine.publish_event(signal)
    assert received.wait(5)
    assert engine._queue.get_nowait() is signal
