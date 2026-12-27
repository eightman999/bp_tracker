"""Exercise the public CLI with synthetic data in an isolated directory."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "bp_tracker.py"


class TestCLI(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.readings = self.root / "readings.txt"
        self.readings.write_text(
            "110 68 70 20220101.0730\n"
            "120 72 65 20220102.1800\n"
            "130 74 68 20220103.0800\n"
        )

    def run_cli(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def test_help_needs_no_data(self):
        output = self.run_cli("--help")
        for option in ("--file", "--add", "--range"):
            self.assertIn(option, output)

    def test_default_file(self):
        folder = self.root / "data"
        folder.mkdir()
        self.readings.rename(folder / "bp_numbers.txt")
        output = self.run_cli()
        self.assertIn("Systolic 130 ", output)
        self.assertIn("Systolic Average 120 ", output)

    def test_add_appends_and_reports_new_reading(self):
        before = self.readings.read_text()
        output = self.run_cli("--file", self.readings, "-a", "114", "70", "60")
        after = self.readings.read_text()
        self.assertTrue(after.startswith(before))
        self.assertRegex(after[len(before):], r"^114 70 60 \d{8}\.\d{4}\n$")
        self.assertIn("Systolic 114 ", output)

    def test_add_creates_new_file(self):
        self.run_cli("-f", "new.txt", "--add", "112", "70", "60")
        self.assertTrue((self.root / "new.txt").read_text().startswith("112 70 60 "))

    def test_range_includes_both_endpoints(self):
        output = self.run_cli("-f", self.readings, "-r", "20220101", "20220102")
        self.assertIn("Systolic 120 ", output)
        self.assertIn("Systolic Average 115 ", output)

    def test_start_only_range(self):
        output = self.run_cli("-f", self.readings, "--range", "20220102")
        self.assertIn("Systolic Average 125 ", output)

    def test_empty_range(self):
        output = self.run_cli(
            "-f", self.readings, "-r", "20200101", "20200102", expected=1
        )
        self.assertIn("No readings", output)

    def test_missing_file(self):
        output = self.run_cli("-f", "missing.txt", expected=1)
        self.assertIn("missing.txt", output)
