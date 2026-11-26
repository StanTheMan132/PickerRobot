from picker.engine import State

from .picklijst import shortage
from .wacht_op_vision import poll_scan, request_scan

MAX_RECOVERY = 2


class Nacontrole(State):
    """Take a control picture and check the rest on the plate matches the recipe."""

    name = "NACONTROLE"
    targets = frozenset({"KIEPEN", "VERSPREIDEN", "BIJVOEREN"})

    def entry(self, ctx):
        request_scan(ctx)

    def do(self, ctx, t):
        r = poll_scan(ctx, t)
        if r is None:
            return None
        count = r.counts.get(ctx.item.part_type, 0)
        target = ctx.item.count
        if count == target:
            return "KIEPEN"
        if count < target:
            return shortage(ctx, count)
        if ctx.h < MAX_RECOVERY:
            ctx.h += 1
            return "VERSPREIDEN"
        ctx.raise_fault("HERSTEL_MAX", f"{count} {ctx.item.part_type} on plate after {ctx.h} recovery rounds")
        return None
