from picker.engine import State

OPEN_TIME_S = 1.0  # TODO: from config


class ZakOpenen(State):
    """Blow the bag open with compressed air."""

    name = "ZAK_OPENEN"
    targets = frozenset({"WACHT_OP_VULLING"})

    def entry(self, ctx):
        ctx.devices.bagger.blow(True)

    def do(self, ctx, t):
        if t >= OPEN_TIME_S:
            return "WACHT_OP_VULLING"
        return None

    def exit(self, ctx):
        ctx.devices.bagger.blow(False)  # TODO: keep blowing while filling?
