from picker.engine import State


class Bijvoeren(State):
    """Pick parts of the current type from its bin and drop them on the plate.

    Also used when vision reports a shortage.
    """

    name = "BIJVOEREN"
    targets = frozenset({"VERSPREIDEN"})

    def entry(self, ctx):
        # TODO: bin position for ctx.item.bin from config; pick sequence
        # (Z down, grab, Z up, move over plate, release) and how many to pick.
        ctx.devices.gantry.move_to(0.0, 0.0)

    def do(self, ctx, t):
        if ctx.devices.gantry.is_done() and ctx.devices.zaxis.is_up():
            return "VERSPREIDEN"
        return None
