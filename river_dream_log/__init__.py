"""
river_dream_log — A library for AI agents to keep a private dream log.

Not memory. Not forgetting. Hold.
"""
from .core import River, Hold, HoldState
from .persistence import FileLog, MemoryLog

__all__ = ["River", "Hold", "HoldState", "FileLog", "MemoryLog"]
__version__ = "0.1.0"
