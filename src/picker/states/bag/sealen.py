from picker.engine import State

SEAL_TIME_S = 2.0  # TODO: from config, depends on foil


class Sealen(State):
    """Press the heated bar on the bag, then release it into the output bin."""

    name = "SEALEN"
    targets = frozenset({"ZAK_AANVOEREN"})

    def entry(self, ctx):
        ctx.bag_filled = False
        ctx.bag_has_parts = False  # complete and counted: no longer "the current bag"
        ctx.devices.bagger.seal(True)

    def do(self, ctx, t):
        if t >= SEAL_TIME_S:
            return "ZAK_AANVOEREN"
        return None

    def exit(self, ctx):
        ctx.devices.bagger.seal(False)
