"""One stepper axis (CL57Y step/dir driver) driven from the PLC cycle, never blocking.

Same wiring and polarity as the stepper test program (picker/stepper), but
instead of a loop with sleep() the axis gets ``tick()`` every PLC cycle and
makes at most one edge on STEP per tick. So stop and E-stop keep working
while the axis moves.

    axis.jog(+1, 50)   move away from home at 50 steps/s ("heen")
    axis.jog(-1, 50)   move towards home ("terug"); stops at the endstop
    axis.jog(0, 0)     stop
    axis.home(50)      move towards home until the endstop, then position = 0
    axis.tick()        every cycle

Fastest rate: one cycle STEP high, one cycle low -> 1000 / (2 x cycletime_ms).
With cycletime_ms = 10 that is 50 steps/s. The pulse must also be longer than
1.5 x the RevPi bus cycle, or it never reaches the terminal (see picker/stepper/opstart.py).
"""

from __future__ import annotations

import logging
import time
from typing import Callable

log = logging.getLogger("picker.devices.stepper")

TOLERANCE_S = 0.001  # timing jitter of the cycle


class StepperAxis:
    def __init__(
        self,
        sig,
        name: str,
        endstop: str,
        *,
        forward_is_dir_high: bool = True,  # "heen" (away from home) = DIR on
        driver_on_when_enable_high: bool = False,  # tested CL57Y: driver ON when ENABLE output is OFF
        dir_setup_s: float = 0.02,  # wait after changing DIR before the first pulse
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.sig = sig
        self.name = name
        self.step_out = f"{name}_step"
        self.dir_out = f"{name}_dir"
        self.enable_out = f"{name}_enable"
        self.endstop = endstop
        self.forward_is_dir_high = forward_is_dir_high
        self.driver_on_when_enable_high = driver_on_when_enable_high
        self.dir_setup_s = dir_setup_s
        self.clock = clock

        self.position = 0  # steps from home: counted, not measured
        self.homed = False
        self._mode = "idle"  # "idle" / "jog" / "home"
        self._direction = 0  # +1 heen, -1 terug
        self._rate_hz = 0.0
        self._high = False
        self._last_edge = 0.0
        self._dir_level: bool | None = None
        self._dir_changed_at = 0.0

    # --- commands ---------------------------------------------------------------

    def driver(self, on: bool) -> None:
        if self.sig.has_output(self.enable_out):
            self.sig.out(self.enable_out, on == self.driver_on_when_enable_high)

    def jog(self, direction: int, rate_hz: float) -> None:
        """Keep moving in ``direction`` (+1 / -1) until jog(0, ...) or stop()."""
        if direction == 0 or rate_hz <= 0:
            self.stop()
            return
        self._mode, self._direction, self._rate_hz = "jog", 1 if direction > 0 else -1, rate_hz

    def home(self, rate_hz: float) -> None:
        self.homed = False
        self._mode, self._direction, self._rate_hz = "home", -1, rate_hz

    def stop(self) -> None:
        self._mode, self._direction = "idle", 0
        if self._high:
            self.sig.out(self.step_out, False)
            self._high = False

    def at_endstop(self) -> bool:
        return self.sig.inp(self.endstop)

    def is_moving(self) -> bool:
        return self._mode != "idle"

    # --- every cycle ------------------------------------------------------------

    def tick(self) -> None:
        if self._mode == "idle":
            return
        now = self.clock()

        if self._direction < 0 and self.at_endstop():
            if self._mode == "home":
                self.position = 0
                self.homed = True
                log.info("%s homed", self.name)
            self.stop()
            return

        level = (self._direction > 0) == self.forward_is_dir_high
        if level != self._dir_level:
            # New direction: STEP low, set DIR, give the driver time to see it.
            self.sig.out(self.step_out, False)
            self._high = False
            self.sig.out(self.dir_out, level)
            self._dir_level = level
            self._dir_changed_at = now
            return
        if now - self._dir_changed_at < self.dir_setup_s - TOLERANCE_S:
            return

        half_period = 1.0 / (2 * self._rate_hz)
        if now - self._last_edge < half_period - TOLERANCE_S:
            return
        self._high = not self._high
        self.sig.out(self.step_out, self._high)
        self._last_edge = now
        if self._high:
            self.position += self._direction
