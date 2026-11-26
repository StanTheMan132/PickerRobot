from picker.engine import State


class ZakFout(State):
    """A fault is active. Leaves as soon as the main machine cleared it (a level,
    not the reset edge, so the tick order of the machines does not matter)."""

    name = "ZAK_FOUT"
    targets = frozenset({"ZAK_WACHT"})

    def do(self, ctx, t):
        if ctx.fault is None:
            return "ZAK_WACHT"
        return None
