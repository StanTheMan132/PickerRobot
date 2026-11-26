from picker.context import abort_current_bag
from picker.engine import State


class Gestopt(State):
    """Operator pressed stop. Start re-homes and begins the bag again."""

    name = "GESTOPT"
    targets = frozenset({"HOMEN"})

    def entry(self, ctx):
        ctx.devices.stop_main()  # bag module finishes what it is doing (e.g. sealing)
        abort_current_bag(ctx)

    def do(self, ctx, t):
        if ctx.cmd.start:
            return "HOMEN"
        return None
