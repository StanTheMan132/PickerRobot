from picker.engine import State


class Opstarten(State):
    """Power-up: put every output in its safe state.

    TODO: self-test (air pressure, vision Pi reachable, drivers ready).
    """

    name = "OPSTARTEN"
    targets = frozenset({"HOMEN"})

    def entry(self, ctx):
        ctx.devices.safe_off()

    def do(self, ctx, t):
        return "HOMEN"
