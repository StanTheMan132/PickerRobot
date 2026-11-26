"""Red/yellow/green signal tower."""


class StackLight:
    def __init__(self, sig):
        self.sig = sig

    def show(self, red: bool, yellow: bool, green: bool) -> None:
        self.sig.out("light_red", red)
        self.sig.out("light_yellow", yellow)
        self.sig.out("light_green", green)
