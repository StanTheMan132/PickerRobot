"""Devices turn intent into signals. All methods are non-blocking: they set
outputs and return; completion is polled (is_done, is_up, ...)."""

from __future__ import annotations

from dataclasses import dataclass

from .bagger import Bagger
from .gantry import Gantry
from .gripper import Gripper
from .plate import Plate
from .stacklight import StackLight
from .zaxis import ZAxis


# Every logical name the program reads or writes; checked at startup.
REQUIRED_INPUTS = (
    "estop_ok", "start_btn", "stop_btn", "reset_btn", "endstop_x", "endstop_y",
    "axis_x_ready", "axis_y_ready", "axis_fault", "z_up", "z_down", "plate_level", "bag_present",
)
REQUIRED_OUTPUTS = (
    "magnet", "vibrate", "tilt", "valve_z", "valve_blow", "valve_seal", "bag_feed",
    "axis_home", "light_red", "light_yellow", "light_green",
)
# Outputs owned by the main machine; the bag module keeps its own on a normal stop.
MAIN_OUTPUTS = ("magnet", "vibrate", "tilt", "valve_z", "axis_home")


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
    def create(cls, sig) -> "Devices":
        return cls(sig, Gantry(sig), ZAxis(sig), Gripper(sig), Plate(sig), Bagger(sig), StackLight(sig))

    def safe_off(self) -> None:
        """Every output off, then red light on."""
        for name in self.signals.outputs():
            self.signals.out(name, False)
        self.light.show(red=True, yellow=False, green=False)

    def stop_main(self) -> None:
        """Normal stop: main-machine outputs off, bag module untouched, yellow light."""
        for name in MAIN_OUTPUTS:
            self.signals.out(name, False)
        self.light.show(red=False, yellow=True, green=False)


__all__ = ["MAIN_OUTPUTS", "REQUIRED_INPUTS", "REQUIRED_OUTPUTS", "Bagger", "Devices", "Gantry", "Gripper", "Plate", "StackLight", "ZAxis"]
