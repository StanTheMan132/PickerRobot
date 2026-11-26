from picker.engine import State


class ZakFout(State):
    """A fault is active. Leaves on reset once the main machine cleared the fault."""

    name = "ZAK_FOUT"
    targets = frozenset({"ZAK_AANVOEREN"})

    def entry(self, ctx):
        ctx.bag_ready = False
        ctx.bag_filled = False

    def do(self, ctx, t):
        if ctx.cmd.reset and ctx.fault is None:
            return "ZAK_AANVOEREN"
        return None
