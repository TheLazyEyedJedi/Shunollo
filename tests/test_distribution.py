"""Packaging is a reviewed set of files, even when built in a dirty checkout."""

import ast
from pathlib import Path
import runpy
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
