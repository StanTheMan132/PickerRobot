"""RevPi side of the vision link. The vision Pi software itself is out of scope.

Protocol (spec 3): the RevPi sends SCAN (request-id, round-id, profile);
the vision Pi answers RESULT. Only a complete OK result whose request-id
matches may lead to a picklist.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Protocol

Status = Literal["OK", "PARTIAL", "ERROR"]


@dataclass(frozen=True)
class DetectedObject:
    type: str
    x_mm: float
    y_mm: float
    angle_deg: float | None = None


@dataclass(frozen=True)
class ScanResult:
    request_id: int
    capture_id: int
    status: Status
    objects: tuple[DetectedObject, ...] = ()
    counts: dict[str, int] = field(default_factory=dict)


class VisionClient(Protocol):
    def request_scan(self, round_id: int, profile: str) -> int:
        """Send a SCAN request. Returns its request-id. Never blocks."""
        ...

    def poll(self) -> ScanResult | None:
        """Return the result once it has arrived, else None. Never blocks."""
        ...
