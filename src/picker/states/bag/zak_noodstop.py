from picker.engine import State


class ZakNoodstop(State):
    """E-stop. Outputs are already off (main machine's NOODSTOP calls safe_off)."""

    name = "ZAK_NOODSTOP"
    targets = frozenset({"ZAK_AANVOEREN", "ZAK_FOUT"})

    def entry(self, ctx):
        ctx.bag_ready = False
        ctx.bag_filled = False

    def do(self, ctx, t):
        if ctx.signals.inp("estop_ok") and ctx.cmd.reset:
            return "ZAK_FOUT" if ctx.fault else "ZAK_AANVOEREN"
        return None
