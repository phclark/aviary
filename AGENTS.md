# Aviary

Small desktop apps for Windows and Apple Silicon Macs: Kestrel (photos), Swift (video) and Starling (music). [docs/layout.md](docs/layout.md) says where things live. Each app has its own `AGENTS.md`. Read it before you work in that app.

## Rules

- Kestrel, Swift, the packages and the tools use only Blood 0.0.26, its first-party packages and what Windows and macOS provide. Starling has a Python version and a Blood one that will replace it. Its own guide says which is which.
- Apps import packages, never each other. Packages never import apps.
- Windows and Mac are released together, from one commit and one version. Say which of the two you tested. Never claim one from the other.
- This repository is public. Keep personal names, email addresses, local paths, private files and keys out of files and commit messages.
- UI follows [docs/design.md](docs/design.md).
- Nothing an app does tells anyone about the person using it.

## Commands

Run `./nest setup` once after cloning, and once in each new worktree. It gets Blood if it is missing, turns on the git hooks and links the skills for Claude Code. In cmd, write `nest` instead of `./nest`.

| To | Run |
| --- | --- |
| Check files you changed, in seconds | `./nest check [path or name ...]` |
| Test what your changes affect | `./nest test` |
| Test one thing, or everything | `./nest test kestrel`, `./nest test --all` |
| Start an app | `./nest run kestrel` |
| Prove an app works, with pictures | `./nest verify kestrel` |
| Make the file people download | `./nest package kestrel` |
| Find out what is wrong with this computer's setup | `./nest doctor` |

Each step prints one line. A failure prints the error, how to fix it and the command to run again. [tools/nest/README.md](tools/nest/README.md) has the rest.

The check runs by itself after each edit in Claude Code and Codex. The commit hook runs the full tests of everything a commit or merge affects. When either fails, fix the cause. GitHub runs no tests, it only builds and publishes, so never skip the hook and never add tests to the workflows.

`blood guide` explains the language, `blood map --sig '<pattern>'` finds a function, and `blood check` says what is wrong. Do not guess at Blood syntax.

## Skills

The skills in `.agents/skills` come from pstack, except `verify-<app>`, which are ours. They use Cursor's names, so in Claude Code read [the name table](.agents/docs/harness/claude-code.md) once per session. If the `Skill` tool refuses one, read its `SKILL.md` and follow it.

| When | Use |
| --- | --- |
| Before you change code you do not know | `how`, and `why` when the reason matters |
| A new package, or a new shape for data that several files share | `architect` |
| A bug | `tdd`: first a test that fails because of it, then the fix |
| Before a change in `packages` or `tools/nest` | `blast-radius` |
| A design people disagree on, or one that is hard to undo | `interrogate` |
| Before you say an app change works | `verify-<app>` |
| You added or changed a feature | `maintain-verification-skill`, so `verify-<app>` covers it. `create-verification-skill` for a new app |
| Text people read: documents, buttons, messages, release notes | `technical-writing`, then `unslop` |
| A choice one of the `principle-*` skills is about | That skill. The most useful here are `principle-prove-it-works`, `principle-fix-root-causes`, `principle-subtract-before-you-add` and `principle-laziness-protocol` |
| The person asks for it by name | `poteto-mode` |

Do not run a skill for a small change that does not need it.

## Writing

Use plain words and short sentences. Say what something does and stop. No hype, no idioms, no promises. In the apps, a message says what happened and what the person can do next. A commit message says what changed for the reader, in one line under 100 characters.

## Release

1. Set the version with `./nest version kestrel 2.1.0` and commit it. `apps/<name>/VERSION` is the only place that holds it.
2. Once that commit is on `main` and its build passes, push the tag `kestrel-v2.1.0`.
3. The release workflow packages both systems, then publishes one release with both zips and `SHA256SUMS.txt`. If either system fails, nothing is published.

Installed apps find the new release themselves, so its tag and file names must not change. Only push a tag when the person asked for a release.
