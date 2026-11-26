from picker.engine import State


class ZakFout(State):
    """A fault is active. Leaves as soon as the main machine has cleared it (a level,
    not the reset edge, so the tick order of the two machines does not matter)."""

    name = "ZAK_FOUT"
    targets = frozenset({"ZAK_AANVOEREN"})

    def entry(self, ctx):
        ctx.bag_ready = False
        ctx.bag_filled = False

    def do(self, ctx, t):
        if ctx.fault is None:
            return "ZAK_AANVOEREN"
        return None
