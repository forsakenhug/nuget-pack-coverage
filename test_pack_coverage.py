from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPT = Path(__file__).with_name("pack_coverage.py")
CORE = "Example.Core"
GITHUB = "Example.GitHub"


class CLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=SCRIPT.parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def package(self, filename, identifier, entry="package.nuspec"):
        with zipfile.ZipFile(self.root / filename, "w") as archive:
            archive.writestr(entry, '<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd">'
                             f'<metadata><id>{identifier}</id></metadata></package>')

    def check(self, *identifiers):
        opts = [part for i in identifiers for part in ("--expect", i)]
        return subprocess.run([sys.executable, str(SCRIPT), str(self.root), *opts],
                              capture_output=True, text=True)

    def test_missing_pack(self):
        self.package("arbitrary.nupkg", CORE)
        result = self.check(CORE, GITHUB)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"Missing: {GITHUB}", result.stdout)

    def test_all_present_with_nuspec_ids_not_filename(self):
        self.package("arbitrary.nupkg", CORE)
        self.package("different.nupkg", GITHUB)
        self.assertEqual(self.check(CORE.lower(), GITHUB).returncode, 0)

    def test_multiple_versions(self):
        self.package("v1.nupkg", CORE)
        self.package("v2.nupkg", CORE.upper())
        result = self.check(CORE)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Multiple archives", result.stdout)

    def test_unexpected_archive(self):
        self.package("a.nupkg", CORE)
        self.package("b.nupkg", GITHUB)
        self.assertIn("Unexpected package", self.check(CORE).stdout)

    def test_ignores_symbol_sidecars(self):
        self.package("a.nupkg", CORE)
        (self.root / "a.snupkg").write_bytes(b"ignored")
        (self.root / "a.symbols.nupkg").write_bytes(b"ignored")
        self.assertEqual(self.check(CORE).returncode, 0)

    def test_bad_zip_fails(self):
        (self.root / "broken.nupkg").write_bytes(b"not a ZIP")
        self.assertEqual(self.check(CORE).returncode, 2)

    def test_nested_nuspec_is_not_a_manifest(self):
        self.package("a.nupkg", CORE, "content/example.nuspec")
        self.assertEqual(self.check(CORE).returncode, 2)

    def test_duplicate_expected_id_fails(self):
        self.assertEqual(self.check(CORE, CORE.lower()).returncode, 2)


if __name__ == "__main__":
    unittest.main()
