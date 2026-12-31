# Edit through an agent

A coding agent can read and change the song in an open window through a local connection. The window shows the change at once, and it is one undo step.

## Sub-features

- `agent-attach` finds the open window without setup.
- `agent-edit` plans a change, then applies it once.
- `agent-stale` refuses a plan after the person changed the song.
- `agent-export` saves a copy without touching the open file.

## How to get to it (user POV)

- Point an MCP client at `StarlingMCP.exe` next to `Starling.exe`, or at `Starling.app/Contents/Helpers/StarlingMCP` on a Mac.
- From source, run `starling_mcp/launch.py` with the project's Python and `-I`.

## Driving it with probe and windows

Preconditions: the environment is active. No window has to be open. Both checks start their own.

- **From source.** `python -m starling_mcp.probe` ends with exit code 0 and a line on two visible windows.
- **Packaged, on Windows.** `python -m starling_mcp.windows dist/native/Starling` prints `Same packaged window: Window test … -> Visible edit * … -> Window test …`, then `Automatic attach, dirty flag, undo, unchanged file and disconnect passed.`
- **Packaged, on a Mac.** Set `STARLING_TEST_ADAPTER` to the helper's full path and run the probe.
- **Proof.** Keep the output of both.

## Gotchas

- Do not point these checks at the person's open window. They use their own profile folder, and so should you.
- The package must be newer than your change. Run `python -m starling.build --archive` first.
