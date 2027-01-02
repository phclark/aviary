# Transitions

How one clip gives way to the next. Half of a transition lies before the cut and half after it, so the movie stays as long as it was.

## Sub-features

- `join-add` with the small + at a cut, or with J at the cut nearest to the playhead. Where there is one already, J selects it. It starts as a cross dissolve of one second.
- `join-block` is its block at the foot of the film. A click selects it, a drag on either end changes its length on both sides, and Delete leaves a plain cut. It is never longer than the shorter of its two clips.
- `join-kind` has a picture of each kind, made from the two clips. The one under the pointer moves. Fades: cross dissolve, through black, through white, blur. Shapes: wipe, circle open, circle close, clock wipe, barn doors, blinds. Moves: slide, push, uncover, zoom in, zoom out, spin.
- `join-settings` has the duration, the direction and the softness of the edge, each only where it means something.
- `join-all` puts the selected one on every join. **Clip → Remove All Transitions** takes them away.
- `join-sound` lets the sounds of both clips cross over in the same time.

## How to get to it (user POV)

- The + between two clips, **Clip → Add Transition**, or J.

## Driving it with the command line

- **Add and choose.** `--do "Try Sample;Seek 9;Add Transition;Kind Wipe;Way up;Set Softness=40" --shot $P/wipe.png`. The playhead is on the cut, where both clips show.
- **Every kind.** `Kind` and its name, such as `Kind Circle open`. `Seek 5.84` is a little before the middle, and `Hide Controls` gives it room.
- **Length.** `Set Duration=200`, or `Pull End=0.5`, which shows a press that isn't let go yet.
- **The moving picture.** `Over Spin` holds the pointer over that kind. `Wait 600` lets it move on.
- **Playing.** `--do "Try Sample;Mute Preview;Seek 9;Add Transition;Kind Spin;Set Duration=600;Transitions on Every Join;Seek 1;Play;Wait 7000;Report"` plays nothing but transitions. Expect 30 pictures for each second and the worst a few milliseconds late. Use `./nest build swift --release`, because a plain build is several times slower at this.
- **Export.** Export with a transition and compare a frame from the middle of it with the preview at the same `Seek`.

## Gotchas

- A transition belongs to the clip that it brings in and moves with it. A clip that becomes the first one hands its transition to the clip that was first. The second half of a split and a duplicate begin with a plain cut.
- Each clip goes on past its cut with what its file has left. Where there is nothing left, its last or first picture stays, and its sound ends in the middle.
- A transition takes the place of the clips' own fades at that cut. They come back when it is deleted.
- Texts lie over both clips and take no part.
- Two clips of one file need two readers. Try it with a split clip, where both halves are in the picture at once.
