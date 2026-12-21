"""Check a fresh wheel install with python -I -B, outside source imports."""

import argparse
from importlib import import_module, metadata
import os
from pathlib import Path
import sys
import tempfile


def check_imports():
    dist = metadata.distribution("shunollo")
    source = Path(__file__).resolve().parents[1]
    modules = 0
    previous = Path.cwd()
    with tempfile.TemporaryDirectory() as directory:
        try:
            os.chdir(directory)
            for file in sorted(dist.files, key=str):
                if file.parts[0] not in {"shunollo_core", "shunollo_runtime"}:
                    continue
                if file.suffix != ".py":
                    continue
                name = ".".join(file.with_suffix("").parts).removesuffix(".__init__")
                module = import_module(name)
                path = Path(module.__file__).resolve()
                assert path == Path(dist.locate_file(file)).resolve(), name
                assert source not in path.parents or Path(sys.prefix).resolve() in path.parents, name
                modules += 1
            assert modules and not list(Path(directory).iterdir())
        finally:
            os.chdir(previous)
    print(f"Imported {modules} modules from shunollo {dist.version}")


def main():
    if not sys.flags.isolated or not __debug__:
        raise SystemExit("Use -I with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", action="store_true", help="Require the optional Redis driver")
    args = parser.parse_args()
    check_imports()
    if args.runtime:
        import redis
        from shunollo_runtime.thalamus import RedisThalamus
        assert callable(redis.Redis) and callable(RedisThalamus)
    from shunollo_core.models import ShunolloSignal
    from shunollo_runtime.audit import SQLiteAuditMiddleware
    from shunollo_core.perception.count_trace import CountTrace
    trace = CountTrace(period_ns=10**9, samples=(0, 7, None, 7))
    assert CountTrace.decode(trace.encode()) == trace
    assert trace.summary()["positive_peak_offsets_ns"] == ["1000000000", "3000000000"]
    from shunollo_core.perception.count_image import encode_counts, decode_counts
    assert decode_counts(encode_counts([0, 1, 256, 65535]), expected_bins=4) == [0, 1, 256, 65535]
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "audit.sqlite"
        with SQLiteAuditMiddleware(path) as audit:
            audit.on_publish("scalar", {"vector": ShunolloSignal(energy=0.5).to_vector()})
            audit.on_receive("support", {"ticket_id": "example"})
        with SQLiteAuditMiddleware(path) as audit:
            rows = audit.records()
            assert len(rows) == 2
            assert len(rows[0]["payload"]["vector"]) == 18
            assert rows[1]["payload"] == {"ticket_id": "example"}
    from unittest.mock import Mock
    from shunollo_core.memory.base import AbstractMemory
    from shunollo_core.feedback.audit_log import write_audit_log, get_recent_audit_logs
    host = Mock(spec=AbstractMemory)
    host.get_audit_logs.return_value = [{"action": "installed"}]
    write_audit_log("installed", "host-owned", memory=host)
    host.log_audit.assert_called_once_with("installed", "host-owned")
    assert get_recent_audit_logs(memory=host) == [{"action": "installed"}]
    host.get_audit_logs.assert_called_once_with(limit=100)
    from shunollo_core.perception.meta_gene_layer import TraitMemory, summary
    assert summary("new-host")["top_traits"] == []
    first, second = TraitMemory(), TraitMemory()
    first.reconstruct_state({"observer": {"warm_bright": {"count": 3}}})
    assert first.trait_profile("observer") == {"warm": 3, "bright": 3}
    assert second.trait_profile("observer") == {}
    from shunollo_core.perception.generic_transducer import ScalarTransducer
    scalar = ScalarTransducer('installed', value_scale=10)
    scalar.ingest(2, 1000)
    signal = scalar.ingest(4, 1002)
    assert signal.frequency == 0.5 and len(signal.to_vector()) == 18
    assert signal.metadata['mapping_version'] == 'scalar-v2'
    import numpy as np
    from shunollo_core.brain.autoencoder import Autoencoder
    from shunollo_core.brain.neural_net import LinearAssociativeMemory
    imagination = Autoencoder()
    sample = np.zeros(18)
    sample[0] = np.nan
    imagination.train_on_normal(sample)
    assert np.isfinite(imagination.calculate_anomaly_score(sample))
    with tempfile.TemporaryDirectory() as directory:
        brain = LinearAssociativeMemory(input_size=4, reservoir_size=8)
        path = Path(directory) / 'brain'
        brain.save(path)
        restored = LinearAssociativeMemory()
        restored.load(path)
        restored.reset()
        assert restored.forward(np.zeros(4))['classification_score'] == .5
    print("Installed signal model, audit persistence and isolated trait reconstruction: PASS")


if __name__ == "__main__":
    main()
