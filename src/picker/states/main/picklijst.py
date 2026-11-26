from picker.engine import State

MAX_SHORTAGE = 3  # re-feed rounds per part type before giving up (empty bin?)


def shortage(ctx, count: int):
    """Go back to BIJVOEREN, or fault after too many rounds."""
    ctx.s += 1
    if ctx.s > MAX_SHORTAGE:
        ctx.raise_fault(
            "TEKORT_MAX",
            f"only {count} {ctx.item.part_type} after {MAX_SHORTAGE} re-feeds (bin {ctx.item.bin} empty?)",
        )
        return None
    return "BIJVOEREN"


class Picklijst(State):
    """Compare the count with the recipe; list the surplus parts to put back."""

    name = "PICKLIJST"
    targets = frozenset({"BIJVOEREN", "OPPAKKEN"})

    def do(self, ctx, t):
        part = ctx.item.part_type
        count = ctx.last_scan.counts.get(part, 0)
        if count < ctx.item.count:
            return shortage(ctx, count)
        surplus = count - ctx.item.count
        # TODO: choose pickable parts (free-lying, good grip point), not just the first ones
        ctx.picklist = [o for o in ctx.last_scan.objects if o.type == part][:surplus]
        return "OPPAKKEN"
