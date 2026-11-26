"""Electromagnet gripper (balloon gripper + toolchanger later)."""


class Gripper:
    def __init__(self, sig):
        self.sig = sig

    def grab(self) -> None:
        self.sig.out("magnet", True)

    def release(self) -> None:
        self.sig.out("magnet", False)  # TODO: short reverse pulse to drop remanent parts?
