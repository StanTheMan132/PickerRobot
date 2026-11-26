"""Shared data for all state machines (machine, vision, bag).

Machines talk to each other only through fields here.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable

from .config import MachineConfig
from .io.signals import Signals
from .recipes import Recipe

log = logging.getLogger("picker.context")


@dataclass
class Commands:
    """Operator commands, true for exactly one cycle (rising edge of the button)."""

    start: bool = False
    stop: bool = False
    reset: bool = False


@dataclass(frozen=True)
class Fault:
    code: str
    message: str
    # Optional: returns True while the cause is still present. Reset is refused until it is gone.
    active: Callable[[Any], bool] | None = field(default=None, compare=False)

    def still_active(self, ctx) -> bool:
        return self.active is not None and self.active(ctx)


@dataclass
class Context:
    config: MachineConfig
    signals: Signals
    devices: Any  # picker.devices.Devices
    vision: Any  # picker.vision.VisionClient
    recipe: Recipe
    fault: Fault | None = None
    cmd: Commands = field(default_factory=Commands)
    # vision module hand-off: set scan_request to a profile, read last_scan when done
    scan_request: str | None = None
    request_id: int | None = None
    last_scan: Any = None  # picker.vision.ScanResult
    # TODO: add the data your states share here (current part type, counters, bag flags, ...)

    def raise_fault(self, code: str, message: str = "", active: Callable[[Any], bool] | None = None) -> None:
        """Set a fault. The first fault wins until it is reset."""
        if self.fault is not None:
            log.warning("fault %s (%s) ignored, %s already active", code, message, self.fault.code)
            return
        self.fault = Fault(code, message, active)
        log.error("FAULT %s: %s", code, message)
