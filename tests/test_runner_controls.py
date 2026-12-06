#!/usr/bin/env python3
"""Run the owned engine failure corpus against the shared assertion runner."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class AudioRunnerControls(unittest.TestCase):
    def execute(self, script, timeout):
        subprocess.run([
            "akros", "godot", "test", "--project", str(ROOT), "--script", str(script),
            "--sentinel", f"PASS gd-audio {script.stem}", "--timeout", str(timeout),
            "--assertions-regex", rf"^ASSERTIONS gd-audio {script.stem} ([1-9][0-9]*)$",
            "--", "--audio-driver", "Dummy",
        ], cwd=ROOT, check=True, timeout=timeout + 10)

    def test_failure_corpus_and_restored_pass(self):
        fixtures = ROOT / "tests/runner_fixtures"
        for name in ["runtime_error", "assertion_overwrite", "parse_failure", "timeout"]:
            program = next((fixtures / name).glob("*_test.gd"))
            with self.subTest(control=name), self.assertRaises(subprocess.CalledProcessError):
                self.execute(program, 1 if name == "timeout" else 10)
        self.execute(fixtures / "pass/reachable_test.gd", 30)

    def test_missing_suite_fails(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as directory, self.assertRaises(subprocess.CalledProcessError):
            subprocess.run([
                "akros", "godot", "suite", "--project", str(ROOT), "--directory", directory,
                "--sentinel-prefix", "PASS gd-audio", "--timeout", "30",
            ], cwd=ROOT, check=True, timeout=40)

if __name__ == "__main__":
    unittest.main(verbosity=2)
