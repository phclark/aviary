"""Build the layout library, the packaged app and the release archive."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from hobby.controls import SHARED
from hobby.engine import library_name

from .notices import collect
from .update import MEMBERS, PLATFORM, VERSION

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
APP = (
    ROOT / "dist/native" / ("Starling.app" if sys.platform == "darwin" else "Starling")
)


def build(bundle=False, test=False):
    # Blood reads the nearest workspace. A temporary one keeps Starling out of
    # the repository's own.
    with TemporaryDirectory(prefix="starling-") as d:
        temp = Path(d)
        shutil.copytree(HERE / "studio", temp / "studio")
        shutil.copytree(
            ROOT / "hobby",
            temp / "hobby",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        shutil.copy(HERE / "workspace.blood", temp)
        checks = [["check"], ["test"], ["lint"]] if test else []
        make = ["build", "studio", "--emit", "cdylib", "-o", library_name("starling")]
        for args in (*checks, make):
            subprocess.run(["blood", *args], cwd=temp, check=True)
        shutil.copy(temp / library_name("starling"), HERE)
        if bundle:
            subprocess.run(
                [sys.executable, "-m", "hobby.icon", d], cwd=ROOT, check=True
            )
            collect(temp / "licenses")
            package(temp)


def package(temp):
    from packaging.requirements import Requirement

    icon = temp / ("app.icns" if sys.platform == "darwin" else "app.ico")
    work = ROOT / ".work" / "starling-package"
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--name",
        "Starling",
        "--icon",
        str(icon),
        "--paths",
        str(ROOT),
        "--workpath",
        str(work / "build"),
        "--specpath",
        str(work),
        "--distpath",
        str(APP.parent),
        "--add-binary",
        str(HERE / library_name("starling")) + os.pathsep + "starling",
        "--hidden-import",
        "mido.backends.rtmidi",
        "--hidden-import",
        "rtmidi",
        "--hidden-import",
        "pedalboard_native",
        "--collect-all",
        "_soundfile_data",
        # cffi mentions it for building extensions, which the app never does.
        "--exclude-module",
        "setuptools",
        "--additional-hooks-dir",
        str(HERE / "hooks"),
        "--osx-bundle-identifier",
        "studio.hobby.starling",
    ]
    for source, dest in [
        (ROOT / "VERSION", "."),
        (HERE / "assets", "starling/assets"),
        (ROOT / "hobby/assets", "hobby/assets"),
        (SHARED / "fonts", "assets/fonts"),
        (SHARED / "icons", "assets/icons"),
        (temp / "licenses", "licenses"),
    ]:
        args += ["--add-data", str(source) + os.pathsep + dest]
    for line in (HERE / "requirements.txt").read_text().splitlines():
        if line.strip():
            requirement = Requirement(line)
            if not requirement.marker or requirement.marker.evaluate():
                args += ["--copy-metadata", requirement.name]
    subprocess.run([*args, str(HERE / "__main__.py")], cwd=ROOT, check=True)
    package_agent(work, icon)
    if sys.platform == "darwin":
        finish_mac(APP)
    else:
        extra = {p.name for p in APP.iterdir()} ^ MEMBERS
        if extra:
            raise SystemExit(f"The updater does not expect {extra} in the package.")


def package_agent(work, icon):
    """The agent client runs this console executable with stdin and stdout pipes."""
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--onefile",
            "--console",
            "--name",
            "StarlingMCP",
            "--icon",
            str(icon),
            "--paths",
            str(ROOT),
            "--workpath",
            str(work / "build"),
            "--specpath",
            str(work),
            "--distpath",
            str(APP / "Contents/Helpers" if sys.platform == "darwin" else APP),
            "--copy-metadata",
            "mcp",
            "--add-data",
            str(ROOT / "VERSION") + os.pathsep + ".",
            str(HERE / "agent/stdio.py"),
        ],
        cwd=ROOT,
        check=True,
    )


def finish_mac(app):
    import plistlib

    plist = app / "Contents/Info.plist"
    info = plistlib.loads(plist.read_bytes())
    project = "studio.hobby.starling.project"
    major, minor, patch = map(int, VERSION.split("."))
    info.update(
        CFBundleShortVersionString=VERSION,
        # One whole number that grows with the version. Older local builds used 5.
        CFBundleVersion=str(major * 1_000_000 + minor * 1000 + patch),
        NSMicrophoneUsageDescription=(
            "Starling uses the audio input you select to monitor and record sound."
        ),
        UTExportedTypeDeclarations=[
            {
                "UTTypeIdentifier": project,
                "UTTypeDescription": "Starling Project",
                "UTTypeConformsTo": ["public.data", "public.zip-archive"],
                "UTTypeTagSpecification": {"public.filename-extension": ["starling"]},
            }
        ],
        CFBundleDocumentTypes=[
            {
                "CFBundleTypeName": "Starling Project",
                "CFBundleTypeRole": "Editor",
                "LSHandlerRank": "Owner",
                "LSItemContentTypes": [project],
            }
        ],
    )
    plist.write_bytes(plistlib.dumps(info))
    helper = app / "Contents/Helpers/StarlingMCP"
    subprocess.run(["codesign", "--force", "--sign", "-", helper], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", app], check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", app], check=True)


def archive(path):
    """Write the release asset under the name that the updater looks for."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    if sys.platform == "darwin":
        # Extended attributes would unpack as extra files and break the signature.
        subprocess.run(
            ["ditto", "-c", "-k", "--norsrc", "--keepParent", APP, path], check=True
        )
    else:
        shutil.make_archive(str(path.with_suffix("")), "zip", APP.parent, APP.name)
    print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--test", action="store_true", help="check, test and lint the library first"
    )
    parser.add_argument("--bundle", action="store_true", help="package the app")
    parser.add_argument(
        "--archive",
        type=Path,
        nargs="?",
        const=SHARED.parent / "dist" / f"Starling-{VERSION}-{PLATFORM}.zip",
        help="package the app and write its release archive",
    )
    options = parser.parse_args()
    build(options.bundle or bool(options.archive), options.test)
    if options.archive:
        archive(options.archive)
