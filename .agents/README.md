# Agent skills

`skills`, `agents` and `docs` hold [pstack](https://github.com/cursor/plugins/tree/6806285baa693aa11896f68bdb1b9d12d54ff779/harness/pstack/claude-code), copied from commit `6806285baa693aa11896f68bdb1b9d12d54ff779` of `cursor/plugins`, folder `harness/pstack/claude-code`. It is under the MIT License, in [LICENSE-pstack](LICENSE-pstack). The pictures of its guide are left out.

The `skills/verify-<app>` folders are ours. Everything else is pstack's. Do not edit those files: an update replaces them. Put rules of our own in the root `AGENTS.md`.

Codex reads `.agents/skills` itself. For Claude Code, `./nest setup` links `.claude/skills` and `.claude/docs` to the folders here. The links are not in git, because Windows needs a different kind than a Mac.

## Update pstack

1. Clone `https://github.com/cursor/plugins` outside this repository and check out the new commit. Read what changed in `harness/pstack/claude-code` since the commit above. Skills are instructions that agents follow, so read them as you would read code.
2. Replace pstack's folders in `skills`, and `agents` and `docs`, with the new ones. Keep `skills/verify-*`. Leave out the pictures in `docs/guide`.
3. Copy its license to `LICENSE-pstack`.
4. Write the new commit in this file, in both places.
5. Run `./nest setup` and `./nest check`. Look for a skill that the root `AGENTS.md` names and that is gone or renamed.
