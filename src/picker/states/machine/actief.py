from picker.engine import State


class Actief(State):
    """Production running. Placeholder for the real production states.

    Example of asking the vision module for a count:
        ctx.scan_request = ctx.recipe.items[0].vision_profile
        ... later: ctx.last_scan (set by the vision module when done)
    """

    name = "ACTIEF"
    targets = frozenset({"GEREED"})

    def entry(self, ctx):
        pass  # TODO: start of the production cycle

    def do(self, ctx, t):
        if ctx.cmd.stop:
            return "GEREED"
        # TODO: production cycle
        return None

    def exit(self, ctx):
        ctx.devices.safe_off()  # TODO: decide what a normal stop switches off
