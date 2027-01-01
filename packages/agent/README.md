# agent

Lets assistants work in an open window through the Model Context Protocol. An app adds a small helper program that an assistant starts. The helper finds the app's windows and passes each tool call to one of them. Nothing but Blood and the system is needed.

| To | Use |
| --- | --- |
| Speak the protocol in the helper | `Server.new(name, tools)`. `hear(line)` gives a reply to send or a tool call, `accept(call)` checks its arguments, and `answer(call, outcome)` writes the result |
| Describe the tools | A JSON list with each tool's `name`, `description` and `inputSchema`. The same rules check every call |
| Check JSON against such rules | `faults(root, rule, value)`, which says what is wrong and where |
| Open a door in a window | `Door.open(folder, "kite")`, then `turn(ms)` for requests and `reply(id, json)` for answers, on a thread of its own |
| Ask a window something | `ask(path, "kite", json, ms)` |
| Find the folder both sides use | `meeting_place("Kite")`. `KITE_AGENT_DIR` moves it, for tests |

`Server` knows the protocol versions 2024-11-05, 2025-03-26, 2025-06-18 and 2025-11-25, which begin with a handshake, and 2026-07-28, which doesn't. The first message decides.

## Who may come in

Each window leaves a file with its address and a random key. Only the same person can read the file or open the address: a named pipe on Windows, which also refuses other computers, and a Unix socket on a Mac. Both sides then prove that they know the key. A door has eight places. A client that says nothing for five seconds loses its place. Requests and answers may be 8 MiB long.

A window takes its file along when it closes, and its socket on a Mac. One that is ended by force can't, so the next window to open clears both away, and `clear_left(path, "kite")` does it for a helper. A window keeps its file locked while it runs, and the system drops the lock when the program ends. Only a file that nobody has locked, with an address where nobody listens, is cleared away.

Starling 0.1.0 used the same files and the same proof, so its helper reaches new windows and the new helper reaches old ones.

The door only carries messages. What an assistant may do, and when, is up to the app: see `apps/starling/session.blood`.
