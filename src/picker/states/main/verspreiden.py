from picker.engine import State

SPREAD_TIME_S = 3.0  # TODO: per part type, from config


class Verspreiden(State):
    """Vibrate the plate so parts lie apart for the camera."""

    name = "VERSPREIDEN"
    targets = frozenset({"UITDEMPEN"})

    def entry(self, ctx):
        ctx.devices.plate.vibrate(True)

    def do(self, ctx, t):
        if t >= SPREAD_TIME_S:
            return "UITDEMPEN"
        return None

    def exit(self, ctx):
        ctx.devices.plate.vibrate(False)
