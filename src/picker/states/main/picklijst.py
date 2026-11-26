from picker.engine import State


class Picklijst(State):
    """Compare the count with the recipe; list the surplus parts to put back."""

    name = "PICKLIJST"
    targets = frozenset({"BIJVOEREN", "OPPAKKEN"})

    def do(self, ctx, t):
        part = ctx.item.part_type
        count = ctx.last_scan.counts.get(part, 0)
        if count < ctx.item.count:
            return "BIJVOEREN"
        surplus = count - ctx.item.count
        # TODO: choose pickable parts (free-lying, good grip point), not just the first ones
        ctx.picklist = [o for o in ctx.last_scan.objects if o.type == part][:surplus]
        return "OPPAKKEN"
