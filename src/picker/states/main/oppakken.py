from picker.engine import State


class Oppakken(State):
    """Put the parts on the picklist back in their bin, then park."""

    name = "OPPAKKEN"
    targets = frozenset({"NACONTROLE"})

    def entry(self, ctx):
        pass  # TODO: work through ctx.picklist (move, Z down, grab, move to bin, release)

    def do(self, ctx, t):
        if ctx.devices.gantry.is_done():
            ctx.picklist = []
            return "NACONTROLE"
        return None
