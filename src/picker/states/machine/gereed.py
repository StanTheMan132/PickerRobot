from picker.engine import State


class Gereed(State):
    """Ready and idle. The start button begins production."""

    name = "GEREED"
    targets = frozenset({"ACTIEF"})

    def entry(self, ctx):
        ctx.devices.light.show(red=False, yellow=False, green=True)

    def do(self, ctx, t):
        if ctx.cmd.start:
            return "ACTIEF"
        return None
