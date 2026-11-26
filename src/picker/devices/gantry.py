"""X/Y gantry. The stepper drivers handle the encoders; we command and poll."""

import logging

log = logging.getLogger("picker.devices.gantry")


class Gantry:
    def __init__(self, sig):
        self.sig = sig

    def home(self) -> None:
        """Start homing on both axes."""
        self.sig.out("axis_home", True)  # TODO: real driver homing command / pulse length

    def is_homed(self) -> bool:
        return self.sig.inp("endstop_x") and self.sig.inp("endstop_y")

    def move_to(self, x_mm: float, y_mm: float) -> None:
        """Start a move. Non-blocking: poll is_done()."""
        self.sig.out("axis_home", False)
        log.info("move_to x=%.1f y=%.1f", x_mm, y_mm)  # TODO: driver interface not chosen yet

    def park(self) -> None:
        """Move out of the camera view."""
        log.info("park")  # TODO: park position from config

    def is_done(self) -> bool:
        return self.sig.inp("axis_x_ready") and self.sig.inp("axis_y_ready")

    def has_fault(self) -> bool:
        return self.sig.inp("axis_fault")
