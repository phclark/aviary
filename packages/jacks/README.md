# jacks

Sound devices and MIDI ports through WASAPI and Windows MIDI, or Core Audio and Core MIDI. Nothing else is needed.

| To | Use |
| --- | --- |
| List devices, without opening one | `devices()`, `keyboards()`, `synths()` |
| Learn which output the system uses | `usual_output()` |
| Open a device | `Jack.open(id, input)`. With `hush` an output plays silence, whatever it is given |
| Work with several devices at once | `Link.new(jack, now())` for each of them |
| Send and receive MIDI | `Wires` |
| Ask for the microphone on a Mac | `microphone()` and `ask_microphone()`. Ask only once a person has chosen an input |
| Test without hardware | `simulate(...)`. Its clock, delay and faults are set in `Sim`, and the test moves the time |

One thread owns every `Link`. `wants`, `lead`, `follow` and `pull` ask for no memory and wait for nothing. Opening and closing may take a while, so do both on another thread and hand the `Link` over.

## Two clocks

Every device has a clock of its own, and no two are the same. One output leads, and the sound is worked out at its pace. `follow` sends the same sound to the other output, and `pull` brings an input in. Both read through a resampler whose rate bends by up to 0.2 %, so that the time between what the two devices play or hear stays the same. During a recording, `steady` keeps an input at its distance.

Tests run ten simulated minutes with clocks 200 millionths apart, and two at 96 and 192 kHz. Two outputs stay within 0.14 ms of each other, and a recording stays within 0.3 ms of its place. Nothing is dropped.

`worked()` is how long the processor has worked for this thread. Next to `now()` it tells slow code from a pause that the system made.

## On real devices

`blood run tools/jack-proof` lists what there is and opens nothing. With `-- silence` it keeps an output open and plays silence. Only `-- microphone` opens a microphone.
