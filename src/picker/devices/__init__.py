"""Devices turn intent into signals. All methods are non-blocking: they set
outputs and return; completion is polled (is_done, is_up, ...)."""

from __future__ import annotations

import time
from dataclasses import dataclass

from .bagger import Bagger
from .gantry import Gantry
from .gripper import Gripper
from .plate import Plate
from .stacklight import StackLight
from .stepper_axis import StepperAxis
from .zaxis import ZAxis


# Every logical name the program reads or writes; checked at startup.
REQUIRED_INPUTS = (
    "estop_ok", "start_btn", "stop_btn", "reset_btn", "endstop_x", "endstop_y",
    "axis_x_ready", "axis_y_ready", "axis_fault", "z_up", "z_down", "plate_level", "bag_present",
)
REQUIRED_OUTPUTS = (
    "magnet", "vibrate", "tilt", "valve_main", "valve_z", "valve_blow", "valve_seal", "bag_feed",
    "light_red", "light_yellow", "light_green",
)
# Optional: a stepper axis is only used when all three are in the io_map.
AXIS_OUTPUTS = ("step", "dir", "enable")


@dataclass
class Devices:
    signals: object
    gantry: Gantry
    zaxis: ZAxis
    gripper: Gripper
    plate: Plate
    bagger: Bagger
    light: StackLight

    @classmethod
    def create(
        cls,
        sig,
        clock=time.monotonic,
        x_forward_is_dir_high: bool = True,
        y_forward_is_dir_high: bool = True,
        driver_on_when_enable_high: bool = False,
    ) -> "Devices":
        def axis(name, forward_is_dir_high):
            if not all(sig.has_output(f"{name}_{o}") for o in AXIS_OUTPUTS):
                return None
            return StepperAxis(sig, name, f"endstop_{name}", clock=clock,
                               forward_is_dir_high=forward_is_dir_high,
                               driver_on_when_enable_high=driver_on_when_enable_high)

        gantry = Gantry(sig, axis("x", x_forward_is_dir_high), axis("y", y_forward_is_dir_high))
        return cls(sig, gantry, ZAxis(sig), Gripper(sig), Plate(sig), Bagger(sig), StackLight(sig))

    def tick(self) -> None:
        """Every PLC cycle: devices that need it make their next step (stepper pulses)."""
        for axis in self.gantry.axes():
            axis.tick()

    def safe_off(self) -> None:
        """Axes stopped, every output off, then red light on."""
        for axis in self.gantry.axes():
            axis.stop()
        for name in self.signals.outputs():
            self.signals.out(name, False)
        self.light.show(red=True, yellow=False, green=False)


__all__ = [
    "REQUIRED_INPUTS", "REQUIRED_OUTPUTS", "Bagger", "Devices", "Gantry", "Gripper", "Plate", "StackLight",
    "StepperAxis", "ZAxis",
]
