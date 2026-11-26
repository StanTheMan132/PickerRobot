from picker.engine import State


class Gereed(State):
    """Homed and idle. Start begins the recipe (a new batch once all N bags are done)."""

    name = "GEREED"
    targets = frozenset({"BIJVOEREN"})

    def entry(self, ctx):
        ctx.devices.light.show(red=False, yellow=False, green=True)

    def do(self, ctx, t):
        if not ctx.cmd.start:
            return None
        if ctx.sets_done >= ctx.sets_total:
            ctx.sets_done = 0
        return "BIJVOEREN"
