from picker.context import abort_current_bag
from picker.engine import State


class Fout(State):
    """A fault stopped the machine. Reset clears it and re-homes."""

    name = "FOUT"
    targets = frozenset({"HOMEN"})

    def entry(self, ctx):
        ctx.devices.safe_off()
        abort_current_bag(ctx)
        # TODO: show ctx.fault on the HMI

    def do(self, ctx, t):
        if ctx.cmd.reset:
            ctx.fault = None
            return "HOMEN"
        return None
