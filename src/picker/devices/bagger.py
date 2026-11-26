"""Bag module: bags on a roll, air-blow open, heat seal."""


class Bagger:
    def __init__(self, sig):
        self.sig = sig

    def feed(self, on: bool) -> None:
        self.sig.out("bag_feed", on)  # TODO: stepper roller feed, tear-off detection

    def blow(self, on: bool) -> None:
        self.sig.out("valve_blow", on)

    def seal(self, on: bool) -> None:
        self.sig.out("valve_seal", on)  # TODO: heater control

    def bag_present(self) -> bool:
        return self.sig.inp("bag_present")
