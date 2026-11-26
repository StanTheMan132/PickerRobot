from picker.engine import State


class WachtOpVulling(State):
    """Bag is open under the chute. The main machine tilts every part type in;
    after the last one it sets ``ctx.bag_filled``."""

    name = "WACHT_OP_VULLING"
    targets = frozenset({"SEALEN"})

    def entry(self, ctx):
        ctx.bag_ready = True

    def do(self, ctx, t):
        if ctx.bag_filled:
            return "SEALEN"
        return None

    def exit(self, ctx):
        ctx.bag_ready = False
