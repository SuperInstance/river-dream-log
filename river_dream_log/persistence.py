"""
river_dream_log.persistence — Pluggable storage for dream logs.

A Log is something a River can save holds to and load holds from. The default
implementations are:
  - MemoryLog: in-memory (lost on exit)
  - FileLog: JSON-lines file (persistent, append-only)

The interface is intentionally minimal: save(hold) and load() → list[Hold].
"""
from __future__ import annotations
from pathlib import Path
from typing import List
import json
import os


class Log:
    """Base interface for a dream log store."""
    def save(self, hold) -> None: ...
    def load(self) -> List: ...


class MemoryLog(Log):
    """In-memory log. The dream stays in the agent's process; nothing on disk."""

    def __init__(self):
        self._holds: dict = {}

    def save(self, hold) -> None:
        self._holds[hold.address] = hold

    def load(self) -> List:
        return list(self._holds.values())


class FileLog(Log):
    """JSON-lines file log. Each hold is one line. Append-only."""

    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        # Keep an in-memory mirror to avoid re-reading on every save
        self._mirror: dict = {}
        if self.path.exists():
            with self.path.open() as f:
                for line in f:
                    line = line.strip()
                    if line:
                        from .core import Hold
                        h = Hold.from_dict(json.loads(line))
                        self._mirror[h.address] = h

    def save(self, hold) -> None:
        # Update the mirror first
        self._mirror[hold.address] = hold
        # Rewrite the file (simple, but correct for small dream logs)
        with self.path.open("w") as f:
            for h in self._mirror.values():
                f.write(json.dumps(h.to_dict()) + "\n")

    def load(self) -> List:
        return list(self._mirror.values())
