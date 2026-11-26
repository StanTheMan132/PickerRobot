from picker.engine import State


class ZakNoodstop(State):
    """E-stop. Outputs are already off (the main machine calls safe_off)."""

    name = "ZAK_NOODSTOP"
    targets = frozenset({"ZAK_WACHT", "ZAK_FOUT"})

    def do(self, ctx, t):
        if ctx.signals.inp("estop_ok") and ctx.cmd.reset:
            return "ZAK_FOUT" if ctx.fault else "ZAK_WACHT"
        return None
