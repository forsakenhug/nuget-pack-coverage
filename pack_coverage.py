"""Check a clean dotnet pack output against a case-insensitive ID inventory."""
import argparse
import collections
from pathlib import Path
from xml.etree import ElementTree as ET
import zipfile

MAX_MANIFEST = 1024 * 1024


def manifest_id(package):
    with zipfile.ZipFile(package) as archive:
        manifests = [entry for entry in archive.infolist()
                     if "/" not in entry.filename and "\\" not in entry.filename
                     and entry.filename.lower().endswith(".nuspec") and not entry.is_dir()]
        if len(manifests) != 1 or manifests[0].file_size > MAX_MANIFEST:
            raise ValueError(f"{package.name}: expected exactly one root .nuspec (at most 1 MiB)")
        root = ET.fromstring(archive.read(manifests[0]))
        ids = root.findall("./{*}metadata/{*}id")
        if len(ids) != 1 or not (ids[0].text or "").strip():
            raise ValueError(f"{package.name}: expected one package ID")
        return ids[0].text.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("--expect", action="append", required=True, metavar="PACKAGE_ID")
    args = parser.parse_args()
    expected = {value.casefold(): value for value in args.expect}
    if len(expected) != len(args.expect) or any(not value or value != value.strip() for value in args.expect):
        parser.error("Expected IDs must be nonempty and case-insensitively unique.")
    seen = collections.defaultdict(list)
    try:
        for package in sorted(args.artifacts.iterdir()):
            if not package.is_file() or not package.name.lower().endswith(".nupkg"):
                continue
            if package.name.lower().endswith(".symbols.nupkg"):
                continue
            seen[manifest_id(package).casefold()].append(package.name)
    except (OSError, ET.ParseError, zipfile.BadZipFile, RuntimeError, ValueError) as exc:
        parser.exit(2, f"Input error: {exc}\n")
    problems = []
    for key in sorted(expected.keys() - seen.keys()):
        problems.append(f"Missing: {expected[key]}")
    for key, names in sorted(seen.items()):
        if key not in expected:
            problems.append(f"Unexpected package ID {key}: {', '.join(names)}")
        if len(names) > 1:
            problems.append(f"Multiple archives for {key}: {', '.join(names)}")
    for problem in problems:
        print(problem)
    if not problems:
        print(f"OK: {len(expected)} expected NuGet packages")
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
