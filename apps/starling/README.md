# Starling

Starling is a multitrack editor for recorded audio, MIDI performances and drawn notes, for Windows 10 and later and Apple Silicon Macs. It is written in Blood and uses only Blood, its first-party packages and what the system provides. The download is about 4.3 MB. Drop a song, audio file or MIDI file on the window to open it.

- On Apple Silicon, open the `.dmg` file and drag Starling to Applications, or unpack the zip. Then open `Starling.app` or double-click a `.starling` project in Finder. The app is ad hoc signed and has no Apple notarization.
- On Windows, open the `-setup.exe` file to install Starling for your account, or unpack the zip and run `Starling.exe`. Keep `StarlingMCP.exe` and the `_internal` folder next to it, and save your songs somewhere else.

In **Computer keys**, the piano labels the mapped keys and highlights held notes. Press Escape or switch away from the app to release them.

## Try an example

Choose **Porch Light** (bluegrass), **Paper Satellites** (synthwave), **Last Train Home** (jazz ballad), **Night Relay** (techno), **Apricot Sky** (synth-pop) or **Low Tide** (downtempo) on the empty workspace or in **File → Example Songs…**. Each opens a fresh editable copy. Choosing a song leaves it silent. Press Space or click Play to hear it through the computer's own output. Starling follows that output when you change it in the system or unplug it. To use another one, choose it for **Main** in **Devices**: it is kept and wins from then on, and the computer's output stands in only while it is missing. **System default** in the same menu goes back to following. Headphones are set up there as well, and nothing meant for them alone ever moves to another device. **Advanced** lists every device when several share a name.

Change the notes, mixer or effects, then press ⌘S on Mac or Ctrl+S on Windows to save your own project. **New song** returns to an empty workspace.

## Find your way around

- Every action is in the menus **File**, **Edit**, **Track**, **Play** and **View**, with its key. On a Mac they are in the system's menu bar.
- Select a track in **Song** or use its name at the bottom left to switch tracks with a drawer open. Use **Mix** for levels and **Patch** for routing. **Devices** connects hardware and **Outputs** controls what you hear.
- Select **Clip**, **Instrument** or **Effects** along the bottom. Click the same button again, click × or press Escape to close the drawer. Double-click anywhere on a track's header, beside its buttons, to open its instrument, or its effects when it has none. The track's menu renames it. **Details** opens a panel over the right end of the song, which then scrolls past its end, so nothing stays hidden. When space is tight, the drawer temporarily replaces the panel. Rest the pointer on a button to see its name and shortcut.
- Click the **…** on a selected track for its menu. Right-click a clip, an empty lane, a note or a mixer channel for actions on that item. A down arrow opens a menu. Hover for a hint or see **View → Keyboard Shortcuts…**.
- Use **Automation** along the bottom to show a lane. In a small window it is the curve after **Effects**. Choose a parameter under the track name, then click the line to add a point. Drag an existing point to move it. Controls marked **Auto** show the current value. Open their menu to edit the curve or clear it and keep the value at the playhead. Undo restores the curve. Right-click a point to delete it. Click **Automation** again to hide the lane.

## Choose a sound

- **Sound library** (key B) holds every instrument: a synth with 187 sounds, acoustic and electric guitar, bass guitar, upright bass with fingers or bow, violin with bow or fingers, banjo, mandolin and a drum kit, the sampler, plug-ins and your own sounds. Search by name or by what you want to hear, such as “warm pad”. The star keeps a favorite.
- Click a sound to try it on the chosen track. Play it with **Play keys**, or press **Play a phrase**. Nothing sounds until you do. **Use sound** or a double click keeps it, and **Cancel** gives back what was there. On a new track a sound brings the effects that suit it, in the same step of undo. Effects that you set up yourself are never replaced.
- **Instrument** shows the controls that matter most. Everything else is behind the tabs. On the synth, the four macros change several things at once. Drag a source such as **LFO 1** onto a control to have it move, and read under **Modulation** what moves what. A double click on a control gives back its usual value, and a right click lets you automate it.
- **Type a value:** click the number beside any slider, in every panel and the mixer, and also the tempo. Enter, Tab or a click anywhere else keeps it as one step of undo, and Tab goes on to the next number. Escape leaves it as it was. The unit is optional: `1.2k`, `1200` and `1.2 kHz` mean the same, `1.5 s` works where milliseconds are shown, pan takes `L30`, `R30` or `center`, and the length of a note takes `1/8`. A number past the limit becomes the limit.
- The wheel and the pitch strip of a keyboard play the instruments. The panel says what they do for this sound. Bowed notes come alive with the wheel, which makes them louder and brighter.

## Use effects

**Effects** shows a track's effects as cards, in the order in which the sound goes through them. Each has a switch, its main controls and a meter. Drag a card by its name to move it, double-click the name for all its controls and presets, or click **…** for its menu. **Add effect** opens all 27 effects with a line about each, and ready-made chains for voice, guitar, bass, drums, synth and the whole mix. Compressor, gate and a few others can follow another track, so that a bass makes room for the kick.

Songs from Starling 0.1.0 keep the effects and instruments they were made with and sound as before. **Use the new effect instead** in a card's menu changes one over.

## Let a drummer play

Choose **Add Track → Drummer**. Pick a style and a player, then drag the dot: to the right the beat gets busier, up it gets louder. Switch pieces of the kit on and off, and set fills and swing. **More** has the rest. **Plays along with** there has the kick follow another track, such as the bass. Each clip keeps its own settings, so verse and chorus can differ. **Another take** plays the same settings a little differently. **Turn into notes** gives you ordinary notes to edit. A style never changes the song's tempo by itself: press **Song to … BPM** if you want that of the style.

## Shape single notes

Open the notes of a clip and press **Touch** beside **Quantize**. What you set there belongs to the chosen notes and to no others.

- **Choose notes.** Click one, or drag across the grid with Shift held to take several. Shift-click puts a note to the others or takes it out, and Ctrl+A (⌘A on a Mac) takes all. Moving, deleting, **Velocity**, **Length** and everything under **Touch** then work on all of them, as one step of undo.
- **Stroke** has the quick marks **Staccato**, **Accent**, **fz**, **Slur** and **fp**. Press a mark again to take it away. **fp** sets an accent too, holds it for 0.15 s and is soft after 0.3 s, at any tempo. Below are sliders for the attack, the vibrato and the mute: about 50 is a palm mute, and 100 a dead note. **Joins the note before** chooses between a new stroke, the same one and a slide.
- **Bend** and **Swell** draw the pitch and the loudness within a note. Start with a ready-made shape, such as **Scoop** or **Fade away**. Click the curve to add a point, drag a point to move it, and right-click it to remove it. Alt moves it freely. A curve takes up to 8 points, and every chosen note gets it over its own length.
- **Wheels** draws the pitch and modulation wheels for the whole clip, a bar at a time.

The panel shows only what the track's instrument follows. Strings follow all of it, plucked ones no swell. Notes show what they have: a light edge for an accent, a line to the note before for a slur, a curve for a bend and a darker part where the note is softer. A plug-in or an external instrument gets bends, swells and slurs as MIDI. MIDI bends and swells a whole channel, so only notes that sound alone get them, and attack, vibrato and mute can't be sent.

A song with shaped notes opens in Starling 0.3.0 and later. Others keep the format they had.

## Work with an agent

Open a song or start with an empty window. Ask your agent to inspect the open Starling song and edit it. For example, select a clip and ask “Repeat this clip twice and raise the last copy one octave.” The timeline, piano roll and mixer reflect the changes. Use Undo to revert a whole agent edit and Save to keep it in your project.

An agent can also shape a phrase: pitch bends, the modulation wheel, brightness and the controls of an instrument as curves, and volume or effects as automation. It can also say how each note is played, or change that for many notes at once: accents, slurs, mutes, vibrato, bends and swells. A song with any of that, or with written bends or wheel curves opens in Starling 0.3.0 and later.

It can export a copy as WAV, stems and MIDI as well. Each copy gets a folder of its own that stays, unless the agent names it: the next copy of that name then replaces it. A copy that you opened or changed is yours and stays. The next one is then called “Draft 2”, for example.

Starling connects automatically while open. A local MCP client launches the included `StarlingMCP.exe` on Windows or `Starling.app/Contents/Helpers/StarlingMCP` on macOS, with no arguments. The helper connects to the running app. It never launches another editor. If there are multiple windows, the agent can select the intended song by ID.

Stop playback, recording or Live and finish any active gesture or preview before applying edits. If you change the song while the agent is preparing a change, it must read the new version and plan again. Changing or closing the project invalidates its pending edits.

Local programs running under your account can access open songs through this connection. An agent can see unsaved material and export a copy. Use trusted clients and check what they send to their model provider. No model is bundled with Starling.

A song can change its tempo, in steps and in ramps that go evenly over the beats. For now an agent sets these changes, and a MIDI file opened as a song brings its own. The number in the header shows the tempo at the playhead. Typing there changes it from the last change before the playhead on. Notes, curves, effects, the click and MIDI clock follow, and recordings keep their speed. Starling 0.2.0 can't open such a song.

## Your first recording

1. **Choose what to play.** Start with **Play an instrument** for a synth, kit or sampler. Choose **Use audio input** for clean mono Voice, Guitar through an amp, or clean stereo Line. Open **Devices** at the bottom of the rail. Choose Main or Headphones and assign any inputs you’ll use. No microphone opens on startup.
2. **Hear the result.** Click a key or pad, or press **K** and play the computer keyboard with **A W S E D F T G Y H U J K**. Press Escape to leave keyboard mode. In Instrument, A shows the piano shortcut when keyboard mode is off. Shift+A opens automation there. Enable **Live** on a track to hear an attached instrument through its effects while stopped or playing. Open the Live count beside Record to see which inputs are on. Select headphones before enabling a microphone.
3. **Record.** Click **Arm** on each track to keep, then the red Record button. Arm and Live are independent. The recording options in the bottom strip set the count-in, click, loop and punch range. The red range shows punch recording and must fit inside an active loop. Choose a missing input directly in Record. Record again to finish while playback continues, or Stop to finish and rewind. Audio recordings retain the dry take so you can change the sound later.
4. **Edit.** Double-click an empty space on an instrument track to make a clip. Double-click a clip to edit it. Right-click it for its menu, where **Split at playhead** and **Split here** cut it. Draw notes or kit steps. Use the octave buttons to reach notes above or below the grid. Expand Notes to see two octaves. The plus at the last bar extends the clip. In Chords, each + adds a full bar and advances to the next. Duplicate selects the copy and skips occupied space. Drag the ruler to loop complete bars, or hold Alt for sixteenths. Drag a selected clip edge to trim or extend, or use the clip menu to enter its length. Alt bypasses movement snapping. To combine takes, open **Takes**, choose a pass, drag a phrase, **Listen**, then **Use phrase**. The original takes remain available.
5. **Shape the sound.** Use **Instrument** to adjust a sound or **Library** to try others. Use **Effects** to add or order effects, and save them with **Options → Save these effects as a chain…**. For parallel sound, choose **Side by side with others…** in an effect's menu and put it on path A or B. Consecutive effects on paths share a split, and one that comes **After the one before it** rejoins them. The track sets the blend for its splits. In **Patch**, choose a detector for the compressors of 0.1.0, a room send and a bus or Main output. Circular connections are rejected.
6. **Finish.** Use Mix to set levels and pan. In **Mastering**, analyze the mix, adjust the suggested gain and saturation, hold Compare to check the untreated signal at matched RMS (**Play → Compare with Original** does the same outside the panel) and choose **Keep mastering**. Escape cancels the preview. Save a self-contained `.starling` project with Ctrl+S. Export stereo 24-bit, 48 kHz WAV or a MIDI file. Choose **Stems** in the export window for a folder with one 32-bit float WAV for each track instead. They all have the start and length of the mix and leave out Main's mastering. Added together they are the mix before Main: tracks, buses and a file for the Room. Tracks that play into a bus are part of its file, and lie once more on their own in **Inside buses**. Use **Check peak** to measure the selected export, including mastering. You can cancel a clipping WAV before the destination is replaced. **Show in folder** opens the export location. The headphone balance, monitor trims, click and unrecorded inputs stay out of the WAV.

## Monitoring and hardware

- On macOS, choosing an audio input for the first time asks for microphone access. This includes guitars connected through an audio interface. If access was denied, enable Starling in **System Settings → Privacy & Security → Microphone**, then select the input again.
- If you plug in a new interface during a session, choose **Refresh devices** in an input or output menu. What is in use goes on playing. Two interfaces with the same name get a number that stays theirs.
- Give each track its own input. An interface with two inputs can feed two mono tracks, **Input 1 · Mono** and **Input 2 · Mono**, or one stereo track, all at once. Any sample rate from 44.1 to 192 kHz works. Starling itself works at 48 kHz.
- **Headphones only** in Outputs silences the entire speaker mix. **Phones** on an individual Live row routes just that live source through its built-in track effects to headphones. It bypasses shared sends, buses and detector feeds. The recorded part still plays through the mix. External instruments require the normal monitoring route.
- To use a VST3 plug-in, choose **Connect instrument…** in the sound menu of a Plugin track, or **Plug-in…** in **+ Effect**. The list shows what is installed, and **Browse…** opens one from anywhere. A plug-in is somebody else's program, so use only those you trust. None is loaded when you open a song. Starling offers to do it with **Reconnect plug-ins**, which is also in the **Track** menu. **Plug-in editor** opens its window, and what you change there is kept in the song. The song names the plug-in's file and doesn't contain it.
- Each plug-in runs in a process of its own. If it stops, crashes or can't be found, its track says so and the rest plays on. An effect that is missing lets the sound pass, and an instrument is silent. An export needs all of them.
- Enable each controller in Devices. Choose a playing input and MIDI channel, then use **MIDI Learn** to assign a key, pad or knob to a transport command, track level or instrument parameter. The project stores these mappings. A keyboard may appear as several ports: the first one usually plays notes, and the others are for programs that know the keyboard. Pads often play on channel 10. Pitch and modulation strips are recorded, played by the built-in instruments and sent to external ones. The synth, kit and sampler of Starling 0.1.0 don't follow them, but you can assign the modulation strip with MIDI Learn.
- On an external MIDI track, choose the MIDI output and channel, then the interface input and audio channel for its return. Enable **Live** to listen to the return. **Send clock** is optional. From the sound menu, **Arm an audio return** creates a separate audio track. Record the return and mute the external track before WAV export.
- Starling remembers the outputs you chose, enabled MIDI inputs, monitor levels, count-in and recording offset on this computer. Listening or opening Devices or Outputs reconnects matched devices. No audio input or Live monitoring is restored automatically. Check the output assignments and monitoring level before a performance.
- After an interruption, open a recovery as a copy and save to a new location. The Recovery panel also offers an explicit discard action. Starling keeps projects local.

## Shortcuts

On macOS, use Command (⌘) for Ctrl and Option for Alt. Press H to hide the controls and ⌘H to hide Starling. Swipe horizontally over the song to pan along the timeline.

| Action | Key |
| --- | --- |
| Play or return to playback start | Space |
| Previous or next clip / note | Left or Right |
| Choose from the clip or note list | Ctrl+G |
| Record | R |
| Loop | L |
| Split at playhead | X |
| Edit clip | Enter |
| New track, duplicate clip | Ctrl+T, Ctrl+D |
| Library, automation | B, A (Shift+A in Instrument) |
| Details, hide controls | I, H |
| Undo, redo | Ctrl+Z, Ctrl+Shift+Z |
| Save as, export | Ctrl+Shift+S, Ctrl+E |

## Updates

A downloaded Starling asks GitHub for a newer release at most once a day. Nothing about you or your songs is sent. When there is one, Starling offers it in the window, and the **View** menu keeps it at hand. It downloads nothing until you choose **Download update**, because you may be recording. Then choose **Restart to update** once your song is saved, nothing records and no other Starling window is open. Your song opens again afterwards. If you don't restart, the new version is installed the next time you open Starling. If it doesn't open on your computer, the version you had comes back with your song and says so.

Starling checks the download against the published SHA-256 before it unpacks anything. If the power fails in the middle of the change, the next start puts the earlier version back. Other files in Starling's folder stay.

Starling 0.1.0 updates to this version by itself. Songs, presets, effect packs, recovery copies and settings stay where they are, and both versions read them.

The apps are not signed by a registered developer, so Windows SmartScreen and macOS Gatekeeper warn the first time. On a Mac, open **System Settings → Privacy & Security** and choose **Open Anyway**.

## License

Starling is under the [MIT License](../../LICENSE). Choose **File → About Starling**, then **Licenses and notices**, to read it and the licenses of Blood, the font and the icons, which the download also carries.

## Build

From the top folder, on Windows with Git and [LLVM](https://releases.llvm.org) 16 or newer, or on a Mac with Apple's command line tools:

```sh
./nest setup
./nest run starling
```

`./nest package starling` writes the download to `dist`.

## What it can't do

- It has a fixed 4/4 grid, a main mix and one headphone mix. There are no free patch networks, time stretching or MPE editing.
- It hosts VST3 plug-ins with up to two channels, and no Audio Units. It doesn't make up for the delay that a plug-in adds, and it can't automate a plug-in's controls.
- Mastering uses peak and RMS levels, gain and soft saturation. It shows sample peaks. It does not measure peaks between samples, or LUFS.
- A MIDI file becomes a track for each channel. Starling picks an instrument for it by the program in the file, such as Violin, Electric guitar or a synth sound, and the drum kit for channel 10. Choose another in **Instrument**.
- WAV, AIFF, AU, CAF, FLAC, MP3, M4A, AAC, OGG and Opus files can be imported, and WMA on Windows. On Windows, OGG and Opus need the Web Media Extensions that come with the system.

Try your devices, their delay and what happens when one is unplugged before you rely on Starling for a session. The automated tests use simulated devices.
