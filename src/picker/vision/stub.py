"""Vision stand-in for development: answers every scan after a short delay."""

from __future__ import annotations

import time
from typing import Callable

from .client import DetectedObject, ScanResult


class StubVisionClient:
    """Returns a canned result ``delay_s`` after each request.

    - ``count_for[profile]``: how many parts the stub "sees" (default 0).
    - ``next_count`` / ``next_status`` / ``force_request_id``: one-shot overrides
      for the next result (handy in tests).
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic, delay_s: float = 0.5) -> None:
        self._clock = clock
        self.delay_s = delay_s
        self.count_for: dict[str, int] = {}
        self.next_count: int | None = None
        self.next_status: str = "OK"
        self.force_request_id: int | None = None
        self._last_id = 0
        self._capture_id = 0
        self._pending: tuple[float, ScanResult] | None = None

    def request_scan(self, round_id: int, profile: str) -> int:
        self._last_id += 1
        self._capture_id += 1
        n = self.next_count if self.next_count is not None else self.count_for.get(profile, 0)
        rid = self.force_request_id if self.force_request_id is not None else self._last_id
        objects = tuple(DetectedObject(profile, 10.0 * i, 10.0, 0.0) for i in range(n))
        result = ScanResult(rid, self._capture_id, self.next_status, objects, {profile: n})
        self._pending = (self._clock() + self.delay_s, result)
        self.next_count, self.next_status, self.force_request_id = None, "OK", None
        return self._last_id

    def poll(self) -> ScanResult | None:
        if self._pending is None or self._clock() < self._pending[0]:
            return None
        result = self._pending[1]
        self._pending = None
        return result
