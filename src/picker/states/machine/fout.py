from picker.engine import State


class Fout(State):
    """A fault stopped the machine. Reset clears it once its cause is gone."""

    name = "FOUT"
    targets = frozenset({"OPSTARTEN"})

    def entry(self, ctx):
        ctx.devices.safe_off()
        # TODO: show ctx.fault on the HMI

    def do(self, ctx, t):
        if ctx.cmd.reset and not (ctx.fault and ctx.fault.still_active(ctx)):
            ctx.fault = None
            return "OPSTARTEN"
        return None
