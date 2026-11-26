"""Vibrating plate with tilt mechanism."""


class Plate:
    def __init__(self, sig):
        self.sig = sig

    def vibrate(self, on: bool) -> None:
        self.sig.out("vibrate", on)

    def tilt(self, on: bool) -> None:
        """True tilts the plate towards the bag chute, False brings it back."""
        self.sig.out("tilt", on)

    def is_level(self) -> bool:
        return self.sig.inp("plate_level")
