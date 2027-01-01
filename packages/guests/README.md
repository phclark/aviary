# guests

Loads VST3 plug-ins on Windows and the Mac, each in a process of its own. Nothing else is needed: the interfaces in `vst.blood`, `given.blood` and `window.blood` are written in Blood after the headers of Steinberg's VST3 SDK 3.8.1, whose terms are in `VST3-LICENSE.txt`. VST is a registered trademark of Steinberg Media Technologies GmbH.

A plug-in is a program by someone else. It can crash, hang or end the process it runs in, and with a process of its own it only takes itself along.

| To | Use |
| --- | --- |
| Load a plug-in | `Guest.start(program, word, folder, want)`, then `hear()` until it says `Ready`, `Choose` or `Failed` |
| Have it play | `guest.seat`: `ask` hands a block over, and `take` brings the result |
| Show its window, keep or give back its state | `show`, `fetch`, `give`. What comes of it comes from `hear()` |
| End it | `part()` asks, and `close(ms, quiet)` waits that long and then ends it |
| Be the plug-in's process | `serve()` |

The plug-in's process is the same program, started with one word as its only argument. Its `main` has to call `serve()` for that word before it does anything else.

## The sound

`ask` and `take` are for the thread that makes the sound. They ask for no memory, and `take` waits until the moment it is given at most. A plug-in that isn't ready by then is silent for that block. What it played last fades out within 3 ms, and it fades in again when it is back. Its notes wait for it. After three seconds without an answer `stuck()` is true. Until it answers, `take` says that the sound should go past it. With `patient` a block may take 30 seconds, which is for exports. `fails()` says that it is gone or stuck, and `died()` that it is gone. `simulate(gain)` is a seat without a plug-in for tests of an app.

A `Seat` stays valid after its plug-in has gone, because a song that still plays may hold on to it. Give `close` a true `quiet` only when no sound can reach the seat any more. Otherwise 16 KB stay behind.

Going to another process and back takes about 20 µs on a desktop from 2023, and each plug-in adds about 10 MB of memory.

## The two processes

- Sound goes through shared memory and two signals. On Windows they have no names, and the host hands them to the plug-in's process. On the Mac they have random names until the plug-in's process has opened them, and only the same person may open them.
- Everything else goes over standard input and output as the messages in `wire.blood`. Plug-ins that print get an empty output instead.
- When the host is gone its line closes, and the plug-in's process ends at once, whatever the plug-in is doing.

## States

`state.blood` reads and writes what Starling 0.1.0 kept, which is what JUCE makes of a VST3 plug-in. States of Audio Units are something else.

## Tests

`stub.blood` is a plug-in for tests that crashes, hangs or dawdles when asked. `tools/guest-proof` has real processes:

```
blood build tools/guest-file --emit cdylib -o Trouble.vst3
blood build guestproof.main -o guest-proof.exe
./guest-proof.exe trouble Trouble.vst3
./guest-proof.exe pace <plug-in> <name> 8
```
