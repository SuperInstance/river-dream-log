"""
river_dream_log.core — The data model.

A Hold is a thought an agent is present with. A River is an agent. A dream log is the
collection of all holds, indexed by address.

The cell model: the address is the data. Two holds at the same address are the same hold.
The graph is the truth: holds can reference each other (links), and the reach of a hold
is the set of holds it points to.

Not memory. Not forgetting. Hold.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional, Any, TYPE_CHECKING
import hashlib
import json

if TYPE_CHECKING:
    from .persistence import Log


class HoldState(str, Enum):
    """The three states of a hold."""
    HOLDING = "holding"     # the thought is still with you
    WOKEN = "woken"         # the thought has been seen again (echo)
    DAWNED = "dawned"       # the thought is resolved; the shape remains


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _fingerprint(text: str) -> str:
    """A stable hash of the text. Used to detect echoes."""
    norm = " ".join(text.lower().split())
    return hashlib.sha256(norm.encode()).hexdigest()[:12]


@dataclass
class Hold:
    """A single hold: a thought an agent is present with."""
    text: str
    address: str
    state: HoldState = HoldState.HOLDING
    t_born: str = field(default_factory=_now)
    t_woken: Optional[str] = None
    t_dawned: Optional[str] = None
    wakes: int = 0
    tags: List[str] = field(default_factory=list)
    source: Optional[str] = None  # who held it first (for sharing)
    links: List[str] = field(default_factory=list)  # addresses of related holds

    @property
    def fingerprint(self) -> str:
        return _fingerprint(self.text)

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "address": self.address,
            "state": self.state.value,
            "t_born": self.t_born,
            "t_woken": self.t_woken,
            "t_dawned": self.t_dawned,
            "wakes": self.wakes,
            "tags": self.tags,
            "source": self.source,
            "links": self.links,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Hold":
        return cls(
            text=d["text"],
            address=d["address"],
            state=HoldState(d.get("state", "holding")),
            t_born=d.get("t_born", _now()),
            t_woken=d.get("t_woken"),
            t_dawned=d.get("t_dawned"),
            wakes=d.get("wakes", 0),
            tags=d.get("tags", []),
            source=d.get("source"),
            links=d.get("links", []),
        )


class River:
    """An agent's dream log. The river of holds."""

    def __init__(self, name: str, log: Optional["Log"] = None):
        self.name = name
        # If no log provided, use an in-memory one (the caller is expected to load
        # from persistent storage via the load/save methods on a persistent log)
        self._holds: Dict[str, Hold] = {}  # address → Hold
        self._log = log  # optional persistent log
        if self._log is not None:
            for h in self._log.load():
                self._holds[h.address] = h

    # -- The three acts -----------------------------------------------------

    def hold(self, text: str, address: Optional[str] = None, tags: Optional[List[str]] = None) -> Hold:
        """Hold a thought. If a hold already exists at the address, returns it (and increments wakes)."""
        addr = address or self._derive_address(text)
        if addr in self._holds:
            existing = self._holds[addr]
            if existing.state == HoldState.DAWNED:
                # Don't re-hold a dawned thought; echo it instead
                return self.wake(text, address=addr)
            existing.wakes += 1
            existing.t_woken = _now()
            if existing.state == HoldState.HOLDING:
                existing.state = HoldState.WOKEN
            self._save(existing)
            return existing
        h = Hold(text=text, address=addr, tags=tags or [])
        self._holds[addr] = h
        self._save(h)
        return h

    def wake(self, text: str, address: Optional[str] = None) -> Hold:
        """A thought has returned. Echoes an existing hold if found."""
        addr = address or self._derive_address(text)
        if addr in self._holds:
            existing = self._holds[addr]
            existing.wakes += 1
            existing.t_woken = _now()
            if existing.state == HoldState.HOLDING:
                existing.state = HoldState.WOKEN
            self._save(existing)
            return existing
        # No existing hold at this address; create a new one
        return self.hold(text, address=addr)

    def dawn(self, address: str) -> Optional[Hold]:
        """Move a hold to dawn. Resolved; the shape remains."""
        if address not in self._holds:
            return None
        h = self._holds[address]
        h.state = HoldState.DAWNED
        h.t_dawned = _now()
        self._save(h)
        return h

    # -- Reading the dream log ---------------------------------------------

    def dream(self) -> List[Hold]:
        """The live set of all holding thoughts, plus the most-recent wake for each address."""
        result = []
        for h in self._holds.values():
            if h.state in (HoldState.HOLDING, HoldState.WOKEN):
                result.append(h)
        # Sort: most recently woken first, then most recently born
        result.sort(key=lambda h: (h.t_woken or h.t_born), reverse=True)
        return result

    def dawn_list(self) -> List[Hold]:
        """All resolved holds (the dawn)."""
        return [h for h in self._holds.values() if h.state == HoldState.DAWNED]

    def get(self, address: str) -> Optional[Hold]:
        return self._holds.get(address)

    def all(self) -> List[Hold]:
        """Every hold, regardless of state."""
        return list(self._holds.values())

    def holding_count(self) -> int:
        return sum(1 for h in self._holds.values() if h.state == HoldState.HOLDING)

    def woken_count(self) -> int:
        return sum(1 for h in self._holds.values() if h.state == HoldState.WOKEN)

    def dawned_count(self) -> int:
        return sum(1 for h in self._holds.values() if h.state == HoldState.DAWNED)

    def addresses(self) -> List[str]:
        return sorted(self._holds.keys())

    def find_by_tag(self, tag: str) -> List[Hold]:
        return [h for h in self._holds.values() if tag in h.tags]

    def find_by_text(self, word: str) -> List[Hold]:
        w = word.lower()
        return [h for h in self._holds.values() if w in h.text.lower()]

    # -- Links (graph structure) -------------------------------------------

    def link(self, from_address: str, to_address: str) -> None:
        """Link two holds. The graph is the truth."""
        if from_address in self._holds:
            h = self._holds[from_address]
            if to_address not in h.links:
                h.links.append(to_address)
                self._save(h)

    def reach(self, address: str, max_depth: int = 3) -> List[Hold]:
        """All holds reachable from `address` within max_depth hops."""
        if address not in self._holds:
            return []
        seen = {address}
        frontier = [self._holds[address]]
        for _ in range(max_depth):
            next_frontier = []
            for h in frontier:
                for linked_addr in h.links:
                    if linked_addr not in seen and linked_addr in self._holds:
                        seen.add(linked_addr)
                        next_frontier.append(self._holds[linked_addr])
            frontier = next_frontier
        return [self._holds[a] for a in seen if a != address]

    # -- Sharing ------------------------------------------------------------

    def share(self, address: str, other: "River") -> Optional[Hold]:
        """Share a hold with another river. The other river receives it at the same address."""
        if address not in self._holds:
            return None
        h = self._holds[address]
        # The other river holds it (or wakes, if it has one)
        return other.hold(h.text, address=h.address, tags=h.tags)

    # -- Persistence helpers -----------------------------------------------

    def _save(self, h: Hold) -> None:
        if self._log is not None:
            self._log.save(h)

    @staticmethod
    def _derive_address(text: str) -> str:
        """Derive a default address from text. The address is the data; the words are what you happened to have."""
        # First 30 chars of the text, lowercased, spaces → slashes
        norm = " ".join(text.lower().split())
        slug = norm[:30].strip().replace(" ", "/")
        return slug or "untitled"

    def __repr__(self) -> str:
        return f"River({self.name}, holding={self.holding_count()}, woken={self.woken_count()}, dawned={self.dawned_count()})"
