# nest

One command for checking, testing, building and releasing everything in this repository. It is written in Blood. `./nest` in the root finds Blood 0.0.26, or downloads it into `.work/blood` and checks its SHA-256, then builds the runner when its source changed. `nest.cmd` does the same from cmd and PowerShell. It needs Git and clang, which Blood links with.

`./nest help` lists the commands.

- `check` runs the repository rules and `blood check`. Given files, it checks the targets they belong to and everything built on those. `--only` leaves out what is built on them.
- `test` checks and tests what your changes affect. The check comes first because `blood test` does not look at code that no test reaches. `--all` runs everything. `--deep` adds the packages a named app is built from.
- `build` puts a program that starts in `out/<name>`. `package` makes the zip people download, in `dist`.
- `verify` builds the app, runs its `verify` commands and leaves the pictures in `.work/proof/<name>`. Look at them. A command that succeeds does not prove that a picture is right.
- `affected` prints names as JSON for the workflows.

Set `NEST_BLOOD` or `NEST_PYTHON` to use a certain Blood or Python.

## Describe an app

An app is a folder in `apps` with these files:

| File | Holds |
| --- | --- |
| `VERSION` | The version, such as `2.0.0`. The only place that has it |
| `nest.json` | What the table below lists |
| `README.md`, `AGENTS.md` | For people, and for agents who change it |
| `app.svg` | The bird. nest makes the program's icon from it |
| `package.blood` | Blood apps only. Also add the folder to `workspace.blood`. A folder without one is a Python app |

It also needs `.agents/skills/verify-<name>/SKILL.md`.

| In `nest.json` | Means |
| --- | --- |
| `name` | The name people see. The program, the Mac app and the zip have it too |
| `accent` | The color of the main button in the Windows installer, such as `ffc052`. Use the app's own accent |
| `bundle` | The Mac bundle identifier. Never change it after a release |
| `category` | The Mac App Store category, such as `public.app-category.photography` |
| `documents` | Files the app opens on a Mac, and offers to open on Windows once installed: `[{"name": "Photo", "endings": ["jpg"], "role": "Editor"}]`. With `"own": "org.example.app.project"` the app defines that type itself and opens it first |
| `asks` | What macOS tells the person when the app wants something: `{"NSMicrophoneUsageDescription": "..."}` |
| `programs` | More programs in the download, each with its package: `{"StarlingMCP": "starlingmcp"}`. They are next to the app on Windows and in `Contents/Helpers` on a Mac |
| `inside` | A folder on Windows for everything but the programs. Only Starling uses it, because its version 0.1.0 accepts no other package as an update |
| `max_lines` | The longest file allowed in a Python app |
| `commands` | A list of commands for a step. Each command is a list of words, run in the app's folder without a shell |

A Blood app may list `run` and `verify`. nest does the rest. A Python app lists `setup`, `check`, `test`, `build`, `run`, `verify` and `package`. Use `package.windows` and `package.macos` when the systems differ.

These words are filled in: `{python}`, `{root}`, `{app}`, `{out}`, `{dist}`, `{version}` and `{zip}`, the file that `package` has to make. `run` and `verify` also know `{exe}`, the built program, and `{proof}`, the folder for pictures.

For a Python app, make `apps/<name>/.venv` with Python 3.12 and run `./nest prepare <name>` once.

## What is in a package

Windows: `<Name>/` with `<Name>.exe`, `assets`, `licenses`, `LICENSE`, and `hobby_drop.dll` when the app uses `packages/desk`. Mac: `<Name>.app`, signed ad hoc. Both hold `assets/release.json` with the app, its version and its system. [packages/update](../../packages/update/README.md) reads it. A program made with `build` has none, so it never looks for updates.

## The rules

`rules.blood` holds them: apps do not import each other, packages do not import apps, every foreign function is declared in `package.blood`, files stay under a size limit, there are no home folder paths, email addresses or keys, and every app has the files above. Each message says how to fix the problem.

## Hooks

| Hook | Runs | Finishes in |
| --- | --- | --- |
| After an agent's edit | `nest hook edit`: the rules for that file and `blood check` of the package it is in | 1 to 2 seconds |
| `pre-commit` | `nest hook pre-commit`: rules, checks and all tests of everything the staged files affect, on the staged files alone | Seconds. Up to half a minute with Starling |
| `commit-msg` | `nest hook commit-msg`: a first line of at most 100 characters, and nothing personal | At once |

Claude Code starts the edit hook from `.claude/settings.json`. Codex starts it from `.codex/hooks.json` once you have reviewed and trusted it with `/hooks`. Both get the error back when it fails.

## How it checks one app at a time

Blood checks a whole workspace at once, so one app that does not compile would stop all the others. nest gives each target its own copy in `.work/view/<name>` with only the packages it is built from. After a change to the dependencies in a `package.blood`, run `./nest lock`.
