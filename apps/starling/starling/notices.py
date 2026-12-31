"""Gather the license of every component that the packaged app contains."""

import shutil
import sys
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement

from hobby.controls import SHARED

HERE = Path(__file__).resolve().parent
WORDS = ("license", "licence", "notice", "copying", "copyright", "authors")


def components():
    """Return the packages in both requirement files with everything they need."""
    waiting = [
        Requirement(line)
        for name in ("requirements.txt", "requirements-agent.txt")
        for line in (HERE / name).read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    waiting = [r for r in waiting if not r.marker or r.marker.evaluate()]
    # PyInstaller adds its own start-up code to each program.
    waiting.append(Requirement("pyinstaller"))
    found = {}
    while waiting:
        requirement = waiting.pop()
        info = metadata.distribution(requirement.name)
        name = info.metadata["Name"]
        wanted = {"", *requirement.extras}
        if wanted <= found.get(name, (None, set()))[1]:
            continue
        found[name] = info, wanted | found.get(name, (None, set()))[1]
        if name.lower() == "pyinstaller":
            continue
        for line in info.requires or ():
            need = Requirement(line)
            if not need.marker or any(
                need.marker.evaluate({"extra": extra}) for extra in wanted
            ):
                waiting.append(need)
    return {name: info for name, (info, _) in found.items()}


def license_files(info):
    return [
        info.locate_file(f)
        for f in info.files or ()
        if any(word in f.name.lower() for word in WORDS)
        and f.suffix not in (".py", ".pyc")
        and info.locate_file(f).is_file()
    ]


def collect(out):
    shutil.copytree(HERE.parent / "licenses", out)
    packages = components()
    cocoa = packages.get("pyobjc-framework-Cocoa")
    for name, info in packages.items():
        files = license_files(info)
        # PyObjC distributes its shared MIT notice in the Cocoa wheel.
        # Some framework wheels and the core wheel carry only the license name.
        if (
            not files
            and name.startswith("pyobjc-")
            and cocoa is not None
            and cocoa.version == info.version
            and cocoa.metadata.get("License") == info.metadata.get("License") == "MIT"
        ):
            files = license_files(cocoa)
        if not files:
            raise SystemExit(f"{name} has no license file to ship.")
        for i, file in enumerate(files):
            target = out / name / file.name
            if target.exists():
                target = target.with_stem(f"{target.stem}-{i}")
            target.parent.mkdir(exist_ok=True)
            shutil.copy2(file, target)
    shutil.copy2(SHARED.parent / "LICENSE", out / "MIT.txt")
    shutil.copy2(SHARED / "icons/LICENSE", out / "Lucide icons.txt")
    shutil.copy2(SHARED / "fonts/Manrope-LICENSE.txt", out / "Manrope.txt")
    # Python's own file also covers OpenSSL, libffi, bzip2 and the other
    # libraries inside its installer.
    base = Path(sys.base_prefix)
    python = [base / "LICENSE.txt", base / "lib/python3.12/LICENSE.txt"]
    shutil.copy2(next(f for f in python if f.is_file()), out / "Python.txt")
