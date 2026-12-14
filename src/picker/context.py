"""Shared data for the state machine: config, I/O, recipe, fault and cycle variables."""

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


@dataclass
class CyclusData:
    """Variables of the machine cycle (see picker.machinecyclus)."""

    i: int = 0  # index of the part (recipe item) being picked now
    n: int = 0  # bags finished
    pogingen: int = 0  # pick attempts for part i (vision count was wrong)
    stap: str = ""  # sub-step inside a state, e.g. "omlaag" / "grijpen" / "omhoog"
    stap_start: float = 0.0  # time in state when the sub-step began
    vision_id: int | None = None  # request-id of the running vision count
    ronde: int = 0  # round-id sent to vision, counts up every count
    start_tijd: float | None = None  # time.monotonic() when production started
    pauze_gevraagd: bool = False  # HMI: pause once the current bag is done
    stop_na_zakje: bool = False  # HMI: stop once the current bag is done
    meldingen: set[str] = field(default_factory=set)  # log messages already shown (HANDMATIG)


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
    recipe: Recipe | None = None  # None = no (valid) recipe loaded
    fault: Fault | None = None
    cmd: Commands = field(default_factory=Commands)
    cyclus: CyclusData = field(default_factory=CyclusData)
    hmi: Any = None  # picker.hmi.Registerbank, None = no HMI
    # vision module hand-off (picker.states.vision): set scan_request to a profile, read last_scan when done
    scan_request: str | None = None
    request_id: int | None = None
    last_scan: Any = None  # picker.vision.ScanResult

    def raise_fault(self, code: str, message: str = "", active: Callable[[Any], bool] | None = None) -> None:
        """Set a fault. The first fault wins until it is reset."""
        if self.fault is not None:
            log.warning("fault %s (%s) ignored, %s already active", code, message, self.fault.code)
            return
        self.fault = Fault(code, message, active)
        log.error("FAULT %s: %s", code, message)
