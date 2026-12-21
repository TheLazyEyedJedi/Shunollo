"""Verify both release archives against the checkout without extracting them.

Run with Python 3.11+ and packaging installed. Build the wheel from the sdist.
The entire release directory must contain exactly those two artifacts.
"""

import argparse
import base64
import csv
from email.parser import BytesParser
from email.policy import default
from hashlib import sha256
import io
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LICENSE_HASH = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
PACKAGES = ("shunollo_core/", "shunollo_runtime/")
RESOURCES = {
    "shunollo_core/LICENSE",
    "shunollo_core/configs/signature_rules.yml",
    "shunollo_core/processors/signature_rules.yaml",
}
ROOT_FILES = {"LICENSE", "MANIFEST.in", "README.md", "pyproject.toml"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_files(root):
    lines = (root / "MANIFEST.in").read_text(encoding="utf-8").splitlines()
    rules = [s for s in lines if s and not s.startswith("#")]
    require(rules[:1] == ["global-exclude *"], "The manifest must start empty")
    paths = set()
    for rule in rules[1:]:
        path = rule.removeprefix("include ")
        allowed = re.fullmatch(r"(?:shunollo_core|shunollo_runtime|tests|scripts)/(?:\w+/)*\w+\.py", path)
        require(path != rule and (allowed or path in ROOT_FILES | RESOURCES), f"Unapproved rule {rule}")
        require(path not in paths, f"Duplicate source {path}")
        source = root / path
        require(source.is_file() and source.resolve() == source.absolute(), f"Bad source {path}")
        paths.add(path)
    require(ROOT_FILES | RESOURCES <= paths, "Missing license, metadata or configuration")
    return paths


def admit(name, allowed, seen):
    require(re.fullmatch(r"[a-zA-Z0-9_./-]+", name), f"Unsafe archive name {name!r}")
    require(not name.startswith("/") and not {"", ".", ".."}.intersection(name.split("/")),
            f"Noncanonical path {name!r}")
    require(name.casefold() not in seen, f"Duplicate member {name}")
    require(name in allowed, f"Unreviewed member {name}")
    seen.add(name.casefold())


def wheel_files(path, allowed):
    output, seen = {}, set()
    with zipfile.ZipFile(path) as archive:
        require(not archive.comment, "Unexpected wheel comment")
        for entry in archive.infolist():
            name = entry.filename
            admit(name, allowed, seen)
            require(not entry.comment and not entry.extra and entry.orig_filename == name,
                    f"Unexpected zip metadata {name}")
            mode = stat.S_IFMT(entry.external_attr >> 16)
            require(mode in (0, stat.S_IFREG) and not entry.is_dir(), f"Non-file {name}")
            require(entry.file_size <= 2**21, f"Oversize member {name}")
            output[name] = archive.read(entry)
    require(output.keys() == allowed, f"Missing wheel files {sorted(allowed - output.keys())}")
    return output


def sdist_files(path, prefix, allowed):
    full = {prefix + "/" + p for p in allowed}
    dirs = {str(d) for p in full for d in PurePosixPath(p).parents if d != PurePosixPath(".")}
    output, seen = {}, set()
    with tarfile.open(path, "r:gz") as archive:
        for entry in archive:
            name = entry.name
            admit(name, dirs if entry.isdir() else full, seen)
            require(entry.pax_headers.keys() <= {"mtime", "atime", "ctime"}, f"Unexpected headers {name}")
            if entry.isdir():
                continue
            require(entry.isfile() and 0 <= entry.size <= 2**21, f"Non-file or oversize {name}")
            output[name.removeprefix(prefix + "/")] = archive.extractfile(entry).read()
    require(output.keys() == allowed, f"Missing sdist files {sorted(allowed - output.keys())}")
    return output


def match_payload(actual, expected):
    require(actual.keys() == expected.keys(), "Unexpected or missing files")
    for path in expected:
        require(actual[path] == expected[path], f"Source mismatch {path}")


def verify_record(wheel, record):
    rows = list(csv.reader(io.StringIO(wheel[record].decode("utf-8"))))
    require(len(rows) == len(wheel) and {r[0] for r in rows} == wheel.keys(), "Bad RECORD coverage")
    for name, digest, size in rows:
        if name == record:
            require(not digest and not size, "Bad RECORD self-reference")
            continue
        data = wheel[name]
        encoded = base64.urlsafe_b64encode(sha256(data).digest()).decode().rstrip("=")
        require(digest == "sha256=" + encoded and size == str(len(data)), f"Bad RECORD for {name}")


def lf(data):
    return data.replace(b"\r\n", b"\n")


def verify_metadata(raw, project, readme):
    from packaging.requirements import Requirement

    message = BytesParser(policy=default).parsebytes(raw)
    expected = {
        "Name": "shunollo", "Version": project["version"], "License-Expression": "Apache-2.0",
        "License-File": "LICENSE", "Requires-Python": project["requires-python"],
        "Description-Content-Type": "text/markdown", "Summary": project["description"],
    }
    for key, value in expected.items():
        require(message.get_all(key) == [value], f"Bad {key}")
    require(lf(message.get_payload(decode=True)).rstrip() == lf(readme).rstrip(), "Incorrect long description")
    extras = project["optional-dependencies"]
    require(set(message.get_all("Provides-Extra")) == extras.keys(), "Unexpected extras")
    requirements = [Requirement(value) for value in project["dependencies"]]
    for extra, deps in extras.items():
        requirements.extend(Requirement(f'{dep}; extra == "{extra}"') for dep in deps)
    actual = [Requirement(value) for value in message.get_all("Requires-Dist")]
    require(len(actual) == len(requirements) and set(actual) == set(requirements), "Dependency mismatch")
    require(not any(req.url for req in actual), "Unexpected direct dependency")


def verify(dist, tag=None):
    import tomllib

    src = {name: (ROOT / name).read_bytes() for name in source_files(ROOT)}
    project = tomllib.loads(src["pyproject.toml"].decode("utf-8"))["project"]
    version = project["version"]
    require(project["name"] == "shunollo", "Wrong project")
    require(sha256(lf(src["LICENSE"])).hexdigest() == LICENSE_HASH, "License differs from Apache 2.0")
    if tag is not None:
        require(tag == "v" + version and re.fullmatch(r"\d+\.\d+\.\d+", version), "Wrong release tag")
    base = "shunollo-" + version
    whl, sdist = dist / (base + "-py3-none-any.whl"), dist / (base + ".tar.gz")
    require(set(dist.iterdir()) == {whl, sdist} and all(
        p.is_file() and not p.is_symlink() and p.stat().st_size < 2**24 for p in (whl, sdist)
    ), "Expected exactly one wheel and one sdist")

    egg = "shunollo.egg-info/"
    generated = {"PKG-INFO", "setup.cfg", egg + "SOURCES.txt"}
    source = sdist_files(sdist, base, src.keys() | generated)
    match_payload({p: source[p] for p in source.keys() - generated}, src)
    require(lf(source["setup.cfg"]).strip() == b"[egg_info]\ntag_build = \ntag_date = 0", "Unexpected setup.cfg")
    listed = source[egg + "SOURCES.txt"].decode("utf-8").splitlines()
    require(len(listed) == len(src) and set(listed) == src.keys(), "Unexpected source listing")
    verify_metadata(source["PKG-INFO"], project, src["README.md"])

    meta = base + ".dist-info/"
    metadata = {meta + p for p in ("METADATA", "RECORD", "WHEEL", "top_level.txt", "licenses/LICENSE")}
    expected = {k: v for k, v in src.items() if k.startswith(PACKAGES)}
    wheel = wheel_files(whl, expected.keys() | metadata)
    match_payload({p: wheel[p] for p in wheel.keys() - metadata}, expected)
    require(wheel[meta + "licenses/LICENSE"] == src["LICENSE"], "Wrong wheel license")
    require(wheel[meta + "top_level.txt"].split() == [b"shunollo_core", b"shunollo_runtime"],
            "Wheel namespace mismatch")
    require(re.fullmatch(
        rb"Wheel-Version: 1.0\nGenerator: setuptools \([0-9.]+\)\nRoot-Is-Purelib: true\nTag: py3-none-any\n\n",
        lf(wheel[meta + "WHEEL"])), "Unexpected wheel metadata")
    require(lf(wheel[meta + "METADATA"]) == lf(source["PKG-INFO"]), "Wheel metadata mismatch")
    verify_record(wheel, meta + "RECORD")
    print(f"Validated {len(wheel)} wheel and {len(source)} sdist files for {base}")
    for path in (whl, sdist):
        print(sha256(path.read_bytes()).hexdigest(), path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dist", type=Path)
    parser.add_argument("--tag")
    args = parser.parse_args()
    verify(args.dist, args.tag)
