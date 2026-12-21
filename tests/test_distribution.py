"""Packaging is a reviewed set of files, even when built in a dirty checkout."""

import ast
import io
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tarfile
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
gate = runpy.run_path(str(ROOT / "scripts" / "check_distribution.py"))


def test_all_sources_and_tests_are_explicitly_reviewed():
    selected = gate["source_files"](ROOT)
    actual = {p.relative_to(ROOT).as_posix() for name in
              ("shunollo_core", "shunollo_runtime", "tests", "scripts")
              for p in (ROOT / name).rglob("*.py")}
    assert {p for p in selected if p.endswith(".py")} == actual


def test_engine_imports_only_use_engine_or_declared_libraries():
    # Optional speech and runtime drivers have guarded or deferred imports.
    allowed = sys.stdlib_module_names | {
        "shunollo_core", "shunollo_runtime", "PIL", "networkx", "numpy",
        "pydantic", "pyttsx3", "redis", "scipy", "yaml",
    }
    for path in gate["source_files"](ROOT):
        if not path.startswith(("shunollo_core/", "shunollo_runtime/")) or not path.endswith(".py"):
            continue
        module = ast.parse((ROOT / path).read_bytes(), filename=path)
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                names = [item.name for item in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level:
                names = [node.module]
            else:
                continue
            assert all(n.split(".")[0] in allowed for n in names), (path, names)


@pytest.mark.parametrize("name", [
    "../outside.py", "data/state.json", "/outside", "core\\state.py",
    "core//file.py", "core/./file.py", "C:log", "core/a.py:meta",
])
def test_unapproved_files_never_pass(tmp_path, name):
    path = tmp_path / "example.whl"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(name, b"data")
    with pytest.raises(ValueError):
        gate["wheel_files"](path, {"core/file.py"})


def test_reject_duplicate_portable_names(tmp_path):
    path = tmp_path / "example.whl"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("core/x.py", b"first")
        z.writestr("core/X.py", b"second")
    with pytest.raises(ValueError):
        gate["wheel_files"](path, {"core/x.py", "core/X.py"})


def test_reject_tar_links_even_with_an_allowed_name(tmp_path):
    path = tmp_path / "example.tar.gz"
    with tarfile.open(path, "w:gz") as t:
        item = tarfile.TarInfo("example/LICENSE")
        item.type = tarfile.SYMTYPE
        item.linkname = "../other"
        t.addfile(item)
    with pytest.raises(ValueError):
        gate["sdist_files"](path, "example", {"LICENSE"})


def test_require_exact_payload_and_members():
    compare = gate["match_payload"]
    compare({"a": b"new"}, {"a": b"new"})
    for bad in ({}, {"a": b"old"}, {"a": b"new", "b": b"unexpected"}):
        with pytest.raises(ValueError):
            compare(bad, {"a": b"new"})


def _sample_snapshot():
    # No checkout or Git installation required for the pure policy tests.
    files = {path: b"checked" for path in gate["RESOURCES"] | gate["ROOT_FILES"]}
    files["MANIFEST.in"] = ("global-exclude *\n" + "".join(
        f"include {path}\n" for path in sorted(files)
    )).encode()
    files["docs/guide.md"] = b"docs"
    return files


@pytest.mark.parametrize("name", [
    "example.pcap", "examples/sample.PCAPNG", "capture.cap", "docs/trace.pcap.gz",
    "data/last_summary.json", "tests/cache.sqlite-wal", "state.db", "logs/data.jsonl",
    "private.env", "result.ppm", "examples/not_reviewed.txt", "scripts/unlisted.py",
    "shunollo_core/data/local.py", "Docs/Guide.md", ".github/workflows/other.yml",
])
def test_repository_files_outside_manifest_are_restricted(name):
    files = _sample_snapshot()
    gate["check_snapshot"](files)
    files[name] = b"synthetic"
    with pytest.raises(ValueError):
        gate["check_snapshot"](files)


def test_manifest_cannot_opt_runtime_directory_in():
    files = _sample_snapshot()
    files["MANIFEST.in"] += b"include shunollo_core/data/sample.py\n"
    files["shunollo_core/data/sample.py"] = b"sample = 1"
    with pytest.raises(ValueError, match="Runtime data"):
        gate["check_snapshot"](files)


@pytest.mark.parametrize("payload", [
    bytes.fromhex("d4c3b2a1"), b"\n\r\n\n\0", b"SQLite format 3\x00",
    b"version https://git-lfs.github.com/spec/v1\n",
    b"-----BEGIN " + b"PRIVATE KEY-----", b":".join([b"ab"] * 6),
    b"-".join([b"AB"] * 6), b".".join([b"abcd"] * 3),
])
def test_reject_data_even_under_an_approved_name(tmp_path, payload):
    files = _sample_snapshot()
    files["docs/guide.md"] = payload
    with pytest.raises(ValueError) as error:
        gate["check_snapshot"](files)
    assert payload not in str(error.value).encode()

    name = "core/module.py"
    wheel = tmp_path / "sample.whl"
    with zipfile.ZipFile(wheel, "w") as z:
        z.writestr(name, payload)
    with pytest.raises(ValueError):
        gate["wheel_files"](wheel, {name})

    source = tmp_path / "sample.tar.gz"
    with tarfile.open(source, "w:gz") as archive:
        member = tarfile.TarInfo("sample/" + name)
        member.size = len(payload)
        archive.addfile(member, io.BytesIO(payload))
    with pytest.raises(ValueError):
        gate["sdist_files"](source, "sample", {name})


@pytest.mark.skipif(not shutil.which("git"), reason="Git snapshot test requires Git")
def test_snapshot_reads_committed_and_staged_blobs_not_working_copy(tmp_path, monkeypatch):
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(var, raising=False)

    def git(*args):
        subprocess.run(["git", "-c", "core.autocrlf=false", *args], cwd=tmp_path, check=True)

    git("init", "-q")
    files = _sample_snapshot()
    for name, data in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    git("add", "--force", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "commit", "--no-gpg-sign", "--no-verify", "-qm", "sample")
    guide = tmp_path / "docs" / "guide.md"
    guide.write_bytes(b"binary\0")
    git("add", "docs/guide.md")
    guide.write_bytes(b"clean")
    committed = gate["git_snapshot"](tmp_path, staged=False)
    assert committed == files
    gate["check_snapshot"](committed)
    with pytest.raises(ValueError, match="Binary"):
        gate["check_snapshot"](gate["git_snapshot"](tmp_path, staged=True))

    blob = subprocess.check_output(["git", "rev-parse", "HEAD:docs/guide.md"], cwd=tmp_path)
    git("update-index", "--add", "--cacheinfo", "120000," + blob.decode().strip() + ",alias.md")
    with pytest.raises(ValueError, match="regular file"):
        gate["git_snapshot"](tmp_path, staged=True)
