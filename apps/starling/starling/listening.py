"""Machine-local monitoring choices. Never restore a microphone or a live track."""

import json
from pathlib import Path

from .project import atomic

LIMITS = {
    "offset_ms": (-250, 250),
    "main_level": (-60, 0),
    "head_level": (-60, 0),
    "count_bars": (0, 2),
    "click_gain": (-60, 0),
}
SLOTS = ("Main", "Headphones")


def identity(choice):
    # A PortAudio index is valid only for the current enumeration.
    return [choice.name, choice.host, choice.inputs, choice.outputs]


def device_choices(catalog, current=None):
    """Offer one name per device. Advanced keeps every PortAudio entry."""
    aliases = (
        "microsoft sound mapper",
        "primary sound driver",
        "primary sound capture driver",
    )
    ports = [d for d in catalog.values() if not d.name.casefold().startswith(aliases)]
    names = {d.name.strip() for d in ports}
    groups = {}
    for d in ports or catalog.values():
        name = d.name.strip()
        # Windows MME truncates long names. Avoid guessing between similar devices.
        if len(name) == 31 and getattr(d, "host", "").casefold() == "mme":
            matches = [n for n in names if n != name and n.startswith(name)]
            if len(matches) == 1:
                name = matches[0]
        groups.setdefault(name, []).append(d)

    def priority(d):
        return (
            d.index != current,
            "wasapi" not in getattr(d, "host", "").lower(),
            not getattr(d, "default", False),
        )

    result = []
    for name, group in groups.items():
        default = any(getattr(d, "default", False) for d in group)
        hosts = [getattr(d, "host", "") for d in group]
        if len(hosts) != len(set(hosts)):
            name += " · More in Advanced"
        result.append((not default, name, min(group, key=priority)))
    return [
        (name if other else name + " · Default", device)
        for other, name, device in sorted(result)
    ]


class Listening:
    def __init__(self, root):
        self.path = root / "Listening.json"
        self.outputs = {}
        self.midi = []
        self.levels = {}
        self.muted = set()
        self.private_only = False
        try:
            data = json.loads(self.path.read_text("utf8"))
            if not isinstance(data, dict):
                return
            for slot in SLOTS:
                if isinstance(data.get(slot), list):
                    self.outputs[slot] = data[slot]
            self.private_only = data.get("private_only") is True
            if isinstance(data.get("muted"), list):
                self.muted = {k for k in SLOTS if k in data["muted"]}
            if isinstance(data.get("midi"), list):
                self.midi = [n for n in data["midi"] if isinstance(n, str) and n]
            for name, (low, high) in LIMITS.items():
                v = data.get(name)
                if type(v) in (int, float) and low <= v <= high:
                    self.levels[name] = int(v) if name == "count_bars" else v
        except (ValueError, OSError):
            pass

    def save(self, audio):
        self.levels = {key: getattr(audio, key) for key in LIMITS}
        self.private_only = audio.private_only
        self.muted = set(audio.muted)
        data = {
            **self.levels,
            **self.outputs,
            "midi": self.midi,
            "private_only": self.private_only,
            "muted": sorted(self.muted),
        }
        with atomic(self.path) as tmp:
            Path(tmp).write_text(json.dumps(data), encoding="utf8")

    def apply(self, audio):
        audio.muted = set(self.muted)
        audio.private_only = self.private_only
        for key, value in self.levels.items():
            setattr(audio, key, value)

    def reconnect(self, devices):
        missing = []
        if self.outputs:
            choices = devices.catalog("output").values()
            for slot, saved in self.outputs.items():
                matches = [d for d in choices if identity(d) == saved]
                if len(matches) != 1:
                    missing.append(slot)
                    continue
                try:
                    devices.attach(slot, matches[0])
                except (ValueError, OSError):
                    missing.append(slot)
        for name in self.midi:
            if name not in devices.midi_in:
                try:
                    devices.midi_input(name)
                except (ValueError, OSError):
                    missing.append(name)
        return missing
