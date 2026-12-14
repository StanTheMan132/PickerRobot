"""X/Y gantry on two stepper axes (StepperAxis). An axis that is not wired
(not in io_map) is skipped; for that axis only its endstop input counts."""

import logging

log = logging.getLogger("picker.devices.gantry")

HOME_RATE_HZ = 25  # steps/s while homing


class Gantry:
    def __init__(self, sig, x=None, y=None):
        self.sig = sig
        self.x = x  # StepperAxis or None
        self.y = y

    def axes(self):
        return [a for a in (self.x, self.y) if a is not None]

    def home(self, rate_hz: float = HOME_RATE_HZ) -> None:
        """Start homing: every axis towards its endstop."""
        for axis in self.axes():
            axis.driver(True)
            axis.home(rate_hz)

    def is_homed(self) -> bool:
        x_ok = self.x.homed if self.x else self.sig.inp("endstop_x")
        y_ok = self.y.homed if self.y else self.sig.inp("endstop_y")
        return x_ok and y_ok

    def move_to(self, x_mm: float, y_mm: float) -> None:
        """Start a move. Non-blocking: poll is_done()."""
        log.info("move_to x=%.1f y=%.1f", x_mm, y_mm)  # TODO: move to a position with the StepperAxis

    def park(self) -> None:
        """Move out of the camera view."""
        log.info("park")  # TODO: park position from config

    def is_done(self) -> bool:
        return self.sig.inp("axis_x_ready") and self.sig.inp("axis_y_ready")

    def has_fault(self) -> bool:
        return self.sig.inp("axis_fault")
