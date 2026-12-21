"""Verify a Git snapshot or both release archives without extracting them.

Use --staged or --head with Python 3.10+ and Git. For package verification
use Python 3.11+ and packaging. Build the wheel from the sdist.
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
import subprocess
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


# The source archives on GitHub also contain files outside MANIFEST.in.
REPOSITORY_ONLY = {
    ".gitignore", "shunollo_runtime/pyproject.toml",
    ".github/workflows/ci.yml", ".github/workflows/publish.yml",
}
GUIDE = re.compile(r"(?:(?:\.github|docs)/(?:[A-Za-z0-9_-]+/)*)?[A-Za-z0-9_-][A-Za-z0-9_.-]*\.md")
EXAMPLE = re.compile(r"examples/[A-Za-z0-9_]+\.py")
HARDWARE_ADDRESS = re.compile(
    rb"(?i)(?<![a-z0-9])(?:(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}|"
    rb"(?:[0-9a-f]{4}\.){2}[0-9a-f]{4})(?![a-z0-9])"
)
PRIVATE_KEY = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")
MAX_FILE = 2**21


def check_text(data):
    """All current public files are text. Never print the matching content."""
    require(len(data) <= MAX_FILE, "Oversize public file")
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("Non-UTF-8 public file") from None
    require(not re.search(rb"[\x00-\x08\x0b\x0e-\x1f\x7f]", data), "Binary or control data")
    require(not data.startswith(b"version https://git-lfs.github.com/spec/"), "LFS pointer")
    require(not HARDWARE_ADDRESS.search(data), "Possible hardware address")
    require(not PRIVATE_KEY.search(data), "Possible private key")


def check_snapshot(files):
    """Validate the indexed or committed manifest and the matching Git blobs."""
    require("MANIFEST.in" in files, "Missing manifest")
    require(len({p.casefold() for p in files}) == len(files), "Case collision")
    for name, data in files.items():
        check_text(name.encode())
        check_text(data)
    selected = manifest_paths(files["MANIFEST.in"].decode("utf-8").splitlines())
    require(selected <= files.keys(), "Manifest refers to missing files")
    for name in files.keys() - selected:
        require(name in REPOSITORY_ONLY or GUIDE.fullmatch(name) or EXAMPLE.fullmatch(name),
                "Unapproved file outside the source manifest")


def git_snapshot(root, *, staged):
    """Read exact object bytes, independent of checkout filters and local edits."""
    def git(*args, data=None):
        return subprocess.run(
            ["git", "--no-replace-objects", *args], cwd=root, check=True,
            input=data, stdout=subprocess.PIPE,
        ).stdout

    listing = git("ls-files", "--stage", "-z") if staged else git("ls-tree", "-rz", "HEAD")
    entries = {}
    for entry in listing.rstrip(b"\0").split(b"\0"):
        header, raw_name = entry.split(b"\t", 1)
        mode, middle, last = header.split()
        require(mode in (b"100644", b"100755"), "Expected a regular file")
        require(last == b"0" if staged else middle == b"blob", "Unmerged or non-file entry")
        name = raw_name.decode("utf-8")
        require(name not in entries, "Duplicate source path")
        entries[name] = middle if staged else last

    # Check sizes before buffering the batch, including repeated blobs.
    query = b"".join(oid + b"\n" for oid in entries.values())
    sizes = git("cat-file", "--batch-check", data=query).splitlines()
    total = 0
    for oid, header in zip(entries.values(), sizes, strict=True):
        found, kind, size = header.split()
        require((found, kind) == (oid, b"blob") and 0 <= int(size) <= MAX_FILE,
                "Invalid or oversized Git blob")
        total += int(size)
    require(total <= 32 * 2**20, "Review source size before increasing the limit")
    batch = io.BytesIO(git("cat-file", "--batch", data=query))
    files = {}
    for name, header in zip(entries, sizes, strict=True):
        require(batch.readline() == header + b"\n", "Inconsistent object header")
        files[name] = batch.read(int(header.split()[-1]))
        require(batch.read(1) == b"\n", "Incomplete object")
    require(not batch.read(1), "Unexpected trailing object")
    return files


def manifest_paths(lines):
    rules = [s for s in lines if s and not s.startswith("#")]
    require(rules[:1] == ["global-exclude *"], "The manifest must start empty")
    paths = set()
    for rule in rules[1:]:
        path = rule.removeprefix("include ")
        allowed = re.fullmatch(r"(?:shunollo_core|shunollo_runtime|tests|scripts)/(?:[A-Za-z0-9_]+/)*[A-Za-z0-9_]+\.py", path)
        require(path != rule and (allowed or path in ROOT_FILES | RESOURCES), "Unapproved manifest rule")
        require("data" not in path.casefold().split("/"), "Runtime data directory")
        require(path not in paths, "Duplicate source")
        paths.add(path)
    require(ROOT_FILES | RESOURCES <= paths, "Missing license, metadata or configuration")
    return paths


def source_files(root):
    paths = manifest_paths((root / "MANIFEST.in").read_text(encoding="utf-8").splitlines())
    for path in paths:
        source = root / path
        require(source.is_file() and source.resolve() == source.absolute(), f"Bad source {path}")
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
            require(entry.file_size <= MAX_FILE, f"Oversize member {name}")
            output[name] = archive.read(entry)
            check_text(output[name])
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
            require(entry.isfile() and 0 <= entry.size <= MAX_FILE, f"Non-file or oversize {name}")
            data = archive.extractfile(entry).read()
            check_text(data)
            output[name.removeprefix(prefix + "/")] = data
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
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("dist", nargs="?", type=Path)
    mode.add_argument("--staged", action="store_true", help="Check the index before committing")
    mode.add_argument("--head", action="store_true", help="Check the current commit")
    parser.add_argument("--tag")
    args = parser.parse_args()
    if args.dist is not None:
        verify(args.dist, args.tag)
    elif args.tag is not None:
        parser.error("--tag requires a distribution directory")
    else:
        snapshot = git_snapshot(ROOT, staged=args.staged)
        check_snapshot(snapshot)
        print(f"Validated {len(snapshot)} Git files")
