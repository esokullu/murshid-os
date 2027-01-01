"""Compile and load each UTF-8 locale in a disposable Debian build environment."""
import concurrent.futures
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile


def check(item):
    key, source = item
    base, separator, modifier = source.partition("@")
    locale = base + ".UTF-8" + separator + modifier
    with tempfile.TemporaryDirectory() as temp:
        target = Path(temp) / locale
        result = subprocess.run(
            ["localedef", "--no-archive", "-i", source, "-f", "UTF-8", target],
            capture_output=True, text=True,
        )
        if result.returncode or not (target / "LC_IDENTIFICATION").is_file():
            return key, result.stderr
        loaded = subprocess.run(
            ["locale", "charmap"], env={"LOCPATH": temp, "LC_ALL": locale},
            capture_output=True, text=True,
        )
        if loaded.returncode or loaded.stderr or loaded.stdout.strip() != "UTF-8":
            return key, loaded.stderr or loaded.stdout


if __name__ == "__main__":
    if not Path("/usr/share/i18n/SUPPORTED").is_file():
        sys.exit("Run inside the Debian image with the locales package installed.")
    launcher = sys.argv[1] if len(sys.argv) > 1 else "/usr/local/bin/murshid-os-start"
    languages = runpy.run_path(launcher)["LANGS"]
    expected = sum(line.split()[-1:] == ["UTF-8"]
                   for line in Path("/usr/share/i18n/SUPPORTED").read_text().splitlines())
    if len(languages) != expected:
        sys.exit(f"Found {len(languages)} entries, expected {expected}")
    with concurrent.futures.ThreadPoolExecutor(min(os.cpu_count() or 1, 5)) as pool:
        errors = list(filter(None, pool.map(check, languages.items())))
    print(f"{len(languages)} locales checked, {len(errors)} failed")
    for key, message in errors:
        print(key, message)
    sys.exit(bool(errors))
