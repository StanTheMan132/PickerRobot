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


__all__ = ["Bagger", "Devices", "Gantry", "Gripper", "Plate", "StackLight", "ZAxis"]
