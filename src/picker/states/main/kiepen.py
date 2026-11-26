from picker.engine import State


class Kiepen(State):
    """Tilt the plate into the bag once the bag module has a bag open."""

    name = "KIEPEN"
    targets = frozenset({"BIJVOEREN", "GEREED"})

    def entry(self, ctx):
        self.tilted = False

    def do(self, ctx, t):
        plate = ctx.devices.plate
        if not self.tilted:
            if ctx.bag_ready:
                plate.tilt(True)
                self.tilted = True
            return None
        if not plate.is_level():  # TODO: real check "plate empty and back level"
            return None
        plate.tilt(False)
        ctx.h = 0
        ctx.part_index += 1
        if ctx.part_index < len(ctx.recipe.items):
            return "BIJVOEREN"
        # last part type: this bag is full
        ctx.part_index = 0
        ctx.bag_filled = True
        ctx.sets_done += 1
        return "GEREED" if ctx.sets_done >= ctx.sets_total else "BIJVOEREN"
