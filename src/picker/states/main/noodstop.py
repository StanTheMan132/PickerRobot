from picker.context import abort_current_bag
from picker.engine import State


class Noodstop(State):
    """E-stop pressed. Hardware already cut power and air; software mirrors it."""

    name = "NOODSTOP"
    targets = frozenset({"HOMEN", "FOUT"})

    def entry(self, ctx):
        ctx.devices.safe_off()
        abort_current_bag(ctx)

    def do(self, ctx, t):
        if ctx.signals.inp("estop_ok") and ctx.cmd.reset:
            return "FOUT" if ctx.fault else "HOMEN"
        return None
