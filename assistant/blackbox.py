"""Black Box Recorder: a log that shows when someone has changed it.

Every entry stores a fingerprint (a SHA-256 hash) of its own contents and of
the entry before it. Change or delete an entry in the middle and every
fingerprint after it stops matching, so verify() can name the first entry
that was altered.

Limit: cutting entries off the very end of the file leaves a chain that still
checks out. Keep a copy of the last fingerprint somewhere else if that matters.

Run `python -m assistant.blackbox` to read and check the log, or
`python -m assistant.blackbox demo` to watch it catch a change.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_PATH = "blackbox.jsonl"
START = "0" * 64  # what the first entry points back to


def fingerprint(entry: dict) -> str:
    """The fingerprint of an entry, leaving out its own 'hash' field."""
    body = {key: value for key, value in entry.items() if key != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


class Recorder:
    """Appends entries to one file, one JSON line each."""

    def __init__(self, path: str = DEFAULT_PATH):
        self.path = Path(path)

    def lines(self) -> list[str]:
        if not self.path.exists():
            return []
        return [line for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def entries(self) -> list[dict]:
        """Every readable entry. A line that cannot be read is skipped here and flagged by verify()."""
        found = []
        for line in self.lines():
            try:
                found.append(json.loads(line))
            except ValueError:
                pass
        return found

    def record(self, event: str, **details) -> dict:
        """Add one entry to the end of the log."""
        lines = self.lines()
        try:
            last = json.loads(lines[-1]) if lines else None
            previous = last["hash"] if last else START
        except (ValueError, KeyError, TypeError):
            # The last line is damaged. Chain to its raw text, so verify() still flags it.
            previous = hashlib.sha256(lines[-1].encode("utf-8")).hexdigest()
        entry = {
            "n": len(lines) + 1,
            "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "event": event,
            "details": details,
            "previous": previous,
        }
        entry["hash"] = fingerprint(entry)
        with self.path.open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry

    def verify(self) -> tuple[bool, str]:
        """Check the whole chain. Returns (True, ...) or (False, the first problem found)."""
        previous = START
        lines = self.lines()
        for number, line in enumerate(lines, start=1):
            try:
                entry = json.loads(line)
                stored = entry["hash"]
                chained = entry["previous"]
                position = entry["n"]
            except (ValueError, KeyError, TypeError):
                return False, f"Entry {number} cannot be read."
            if position != number or chained != previous:
                return False, f"Entry {number} is out of place: an entry before it was removed, added or changed."
            if fingerprint(entry) != stored:
                return False, f"Entry {number} was altered: its contents no longer match its fingerprint."
            previous = stored
        return True, f"All {len(lines)} entries are intact."


def show(recorder: Recorder) -> None:
    for entry in recorder.entries():
        print(f"  #{entry['n']} {entry['time']} {entry['event']}: {entry['details']}")
    print("  " + recorder.verify()[1])


def demo() -> None:
    path = Path("blackbox-demo.jsonl")
    path.unlink(missing_ok=True)
    recorder = Recorder(str(path))
    recorder.record("request", visitor="nordvik-cold", asked="40% off")
    recorder.record("decision", by="Ana Costa", choice="rejected", action="40% off for nordvik-cold")
    recorder.record("outcome", note="no discount applied")
    print("1. A log with three honest entries:")
    show(recorder)
    path.write_text(path.read_text(encoding="utf-8").replace('"rejected"', '"approved"'), encoding="utf-8")
    print("\n2. Someone edits entry 2 by hand, changing 'rejected' to 'approved':")
    show(recorder)
    path.unlink()


if __name__ == "__main__":
    if sys.argv[1:] == ["demo"]:
        demo()
    else:
        show(Recorder(sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH))
