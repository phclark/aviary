# Starling

Starling is a Python app. A Blood version comes later. Run every command from this folder with Python 3.12, the packages in `starling/requirements*.txt` and Blood 0.0.26 on PATH. The [README](README.md#build-and-verify) has the setup.

| To | Run |
| --- | --- |
| Build the layout library, once and after a change to a `.blood` file | `python -m starling.build` |
| Start the app | `python -m starling` |
| Test | `python -m starling.build --test`, then `python -m pytest -q starling/tests` |
| Draw every view without audio devices | `python -m starling --self-test .work/views` |
| Lint | `python -m ruff check . && python -m ruff format --check .` |
| Package | `python -m starling.build --archive` |

To prove a change in the window, use the [verify-starling](../../.agents/skills/verify-starling/SKILL.md) skill.

## What differs from Kestrel and Swift

- The rule of Blood and the system only does not apply here. Pin each new package in `starling/requirements.txt`, and check its license: the package is GPLv3, so it must be compatible.
- The Blood code in `starling/studio` and `hobby/media` is not in the root workspace. `starling.build --test` checks, tests and lints it in a temporary one. Without `--test` it only builds.
- Starling draws with `hobby`, not `packages/shell`, and updates itself with `starling/update.py`, not `packages/update`. All three apps share the release names and tags.

## Keep in mind

- Read [hobby/DESIGN.md](hobby/DESIGN.md) before UI work.
- Tests never open a real audio device and never play a sound. Keep it that way.
- Set `STARLING_TEST_PROFILE` to a new folder when you start the app yourself. Otherwise it uses the person's own settings and recovery files.
- The version is in `VERSION` only.
- The Windows package holds exactly what `MEMBERS` in `starling/update.py` lists. The updater refuses a folder with anything else in it.
- Report Windows and Mac results separately. Never claim one from the other.
