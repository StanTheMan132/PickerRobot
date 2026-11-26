from picker.engine import State


class ZakAanvoeren(State):
    """Feed a fresh bag from the roll. Entering here always means a new bag."""

    name = "ZAK_AANVOEREN"
    targets = frozenset({"ZAK_OPENEN"})

    def entry(self, ctx):
        ctx.bag_reject = False
        ctx.bag_ready = False
        ctx.bag_filled = False
        ctx.bag_has_parts = False
        ctx.devices.bagger.feed(True)  # TODO: eject/tear off a rejected half-filled bag first

    def do(self, ctx, t):
        if ctx.devices.bagger.bag_present():
            return "ZAK_OPENEN"
        return None

    def exit(self, ctx):
        ctx.devices.bagger.feed(False)
