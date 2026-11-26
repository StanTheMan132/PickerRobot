"""Shared data for both state machines.

Everything a parent state would hold in a nested state machine lives here.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable

from .config import MachineConfig
from .io.signals import Signals
from .recipes import Recipe, RecipeItem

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
    sets_total: int  # N: bags to make
    sets_done: int = 0  # n: bags finished
    part_index: int = 0  # current recipe item
    h: int = 0  # recovery rounds for the current part type
    s: int = 0  # shortage (re-feed) rounds for the current part type
    picklist: list = field(default_factory=list)
    request_id: int | None = None
    last_scan: Any = None  # picker.vision.ScanResult
    fault: Fault | None = None
    cmd: Commands = field(default_factory=Commands)
    # main <-> bag machine hand-off (see spec 5.4)
    bag_ready: bool = False
    bag_filled: bool = False
    bag_reject: bool = False
    bag_has_parts: bool = False  # something was tilted into the current bag

    @property
    def item(self) -> RecipeItem:
        return self.recipe.items[self.part_index]

    def raise_fault(self, code: str, message: str = "", active: Callable[[Any], bool] | None = None) -> None:
        """Set a fault. The first fault wins until it is reset."""
        if self.fault is not None:
            log.warning("fault %s (%s) ignored, %s already active", code, message, self.fault.code)
            return
        self.fault = Fault(code, message, active)
        log.error("FAULT %s: %s", code, message)


def abort_current_bag(ctx: Context) -> None:
    """Restart the current bag from the first part type (stop/fault/E-stop).

    Finished bags stay counted. A bag that already holds parts is rejected;
    an empty open bag is kept.
    """
    ctx.picklist = []
    ctx.h = 0
    ctx.s = 0
    ctx.part_index = 0
    ctx.last_scan = None
    ctx.request_id = None
    ctx.bag_reject = ctx.bag_has_parts
