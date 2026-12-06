#!/usr/bin/env python3
"""Negative/restored controls for the release archive validator."""

from __future__ import annotations

import hashlib
from pathlib import Path
import stat
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
ADDON = "@aviorstudio_gd-audio"


def rejected(name: str, members: list[tuple[zipfile.ZipInfo | str, bytes]]) -> None:
    with tempfile.TemporaryDirectory(prefix="gd-audio-package-control-") as temporary:
        archive = Path(temporary) / f"{ADDON}.zip"
        with zipfile.ZipFile(archive, "w") as output:
            for member, contents in members:
                output.writestr(member, contents)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        archive.with_name("checksums.txt").write_text(f"{digest}  {archive.name}\n")
        result = subprocess.run(["akros", "package", "--verify-addon", str(archive)], cwd=ROOT, timeout=20)
        if result.returncode:
            print(f"EXPECTED_FAILURE gd-audio package-control={name}")
            return
    raise AssertionError(f"package negative control unexpectedly passed: {name}")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="gd-audio-package-restored-") as temporary:
        archive = Path(temporary) / f"{ADDON}.zip"
        subprocess.run([
            "akros", "package", "--tag", "build", "--addon", ADDON, "--output", temporary,
        ], cwd=ROOT, timeout=20, check=True)
        with zipfile.ZipFile(archive) as source:
            expected = [(member, source.read(member)) for member in source.infolist()]
        rejected("traversal", expected + [("../escape", b"bad")])
        rejected("undeclared", expected + [("tests.gd", b"bad")])
        rejected("missing", expected[:-1])
        rejected("duplicate", expected + [(expected[0][0], b"duplicate")])
        symlink = zipfile.ZipInfo(expected[0][0].filename)
        symlink.create_system = 3
        symlink.external_attr = (stat.S_IFLNK | 0o777) << 16
        rejected("symlink", [(symlink, b"target")] + expected[1:])
        subprocess.run(["akros", "package", "--verify-addon", str(archive)], cwd=ROOT, timeout=20, check=True)
    print("ASSERTIONS gd-audio package_test 6")
    print("PASS gd-audio package_test")


if __name__ == "__main__":
    main()
