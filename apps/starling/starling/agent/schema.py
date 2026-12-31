"""Typed requests shared by the stdio adapter and the desktop."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Beat = Annotated[float, Field(ge=0, le=16384)]
Name = Annotated[str, Field(min_length=1, max_length=80)]
Gain = Annotated[float, Field(ge=-60, le=6)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)


class Section(Input):
    beat: Beat
    name: Name


class Setup(Input):
    op: Literal["song"]
    title: Name | None = None
    bpm: int | None = Field(None, ge=30, le=300)
    sections: list[Section] | None = Field(None, max_length=128)


class AddTrack(Input):
    op: Literal["track"]
    ref: Name
    name: Name
    kind: Literal["Synth", "Kit", "Bus", "Audio", "Sampler"]
    sound: Name | None = None
    sample: Name | None = None


class Mix(Input):
    op: Literal["mix"]
    track: Name
    name: Name | None = None
    gain_db: Gain | None = None
    pan: int | None = Field(None, ge=-100, le=100)
    mute: bool | None = None
    solo: bool | None = None
    send: int | None = Field(None, ge=0, le=100)
    sound: Name | None = None
    parameters: dict[str, int] = Field(default_factory=dict, max_length=12)
    append_pack: Name | None = None
    bus: Name | None = None


class Insert(Input):
    op: Literal["insert"]
    track: Name
    effect: Name
    amount: int | None = Field(None, ge=0, le=100)
    wet: int | None = Field(None, ge=0, le=100)
    bypass: bool | None = None


class Event(Input):
    beat: Beat
    pitch: int = Field(ge=0, le=127)
    length: float = Field(gt=0, le=1024)
    velocity: int = Field(default=96, ge=1, le=127)


class Phrase(Input):
    op: Literal["phrase"]
    track: Name
    start: Beat
    length: float = Field(gt=0, le=1024)
    notes: list[Event] = Field(min_length=1, max_length=1024)
    copies: int = Field(default=1, ge=1, le=64)
    allow_overlap: bool = False


class Recording(Input):
    op: Literal["recording"]
    track: Name
    media: Name
    start: Beat
    allow_overlap: bool = False


class EditClip(Input):
    op: Literal["clip"]
    track: Name
    clip: Name
    start: Beat | None = None
    length: float | None = Field(
        None,
        gt=0,
        le=16384,
        description="Set duration in beats by moving the right edge. Hidden notes and audio are retained.",
    )
    muted: bool | None = None
    transpose: int = Field(default=0, ge=-48, le=48)
    replace_notes: list[Event] | None = Field(None, min_length=1, max_length=1024)
    duplicate: bool = False
    allow_overlap: bool = False
    expression: Literal["keep", "clear"] | None = None


class RemoveClip(Input):
    op: Literal["remove_clip"]
    track: Name
    clip: Name


class RemoveTrack(Input):
    op: Literal["remove_track"]
    track: Name


class Point(Input):
    beat: Beat
    value: float


class Automation(Input):
    op: Literal["automation"]
    track: Name
    lane: Name = Field(
        description="Level, Pan, Room or a built-in instrument control from the catalog."
    )
    points: list[Point] = Field(max_length=256)


Action = Annotated[
    Setup
    | AddTrack
    | Mix
    | Insert
    | Phrase
    | Recording
    | EditClip
    | RemoveClip
    | RemoveTrack
    | Automation,
    Field(discriminator="op"),
]


class Inspect(Input):
    tool: Literal["inspect_song"]


class Catalog(Input):
    tool: Literal["catalog"]


class ReadTrack(Input):
    tool: Literal["read_track"]
    track_id: Name
    clip_id: str = ""
    offset: int = Field(0, ge=0)
    lane: str = ""


class Plan(Input):
    tool: Literal["plan_edit"]
    version: Name
    actions: list[Action] = Field(min_length=1, max_length=128)


class Apply(Input):
    tool: Literal["apply_edit"]
    proposal: Name


class HistoryEdit(Input):
    tool: Literal["history"]
    version: Name
    undo: bool


class Export(Input):
    tool: Literal["save_copy"]
    version: Name
    wav: bool = False
    midi: bool = False


Request = Annotated[
    Inspect | Catalog | ReadTrack | Plan | Apply | HistoryEdit | Export,
    Field(discriminator="tool"),
]
