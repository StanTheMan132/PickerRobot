"""Pneumatic Z axis (Festo DSNU-12-200): main valve (air on the valve block) + Z valve."""


class ZAxis:
    def __init__(self, sig):
        self.sig = sig

    def air(self, on: bool) -> None:
        """Main valve: air on the valve block. Without it the Z valve does nothing."""
        self.sig.out("valve_main", on)

    def down(self) -> None:
        self.sig.out("valve_z", True)

    def up(self) -> None:
        self.sig.out("valve_z", False)

    def is_up(self) -> bool:
        return self.sig.inp("z_up")

    def is_down(self) -> bool:
        return self.sig.inp("z_down")
