from picker.engine import State


def request_scan(ctx) -> None:
    ctx.request_id = ctx.vision.request_scan(ctx.h, ctx.item.vision_profile)
    ctx.last_scan = None


def poll_scan(ctx, t):
    """Return an accepted ScanResult, or None while waiting.

    Raises a fault (and returns None) on timeout, a mismatched request-id, or a
    status other than OK. Only a result accepted here may lead to a picklist.
    """
    r = ctx.vision.poll()
    if r is None:
        if t > ctx.config.vision.timeout_s:
            ctx.raise_fault("VISION_TIMEOUT", f"no result for request {ctx.request_id}")
        return None
    if r.request_id != ctx.request_id:
        ctx.raise_fault("VISION_REQUEST_MISMATCH", f"got {r.request_id}, expected {ctx.request_id}")
        return None
    if r.status != "OK":
        ctx.raise_fault(f"VISION_{r.status}", f"request {r.request_id}")
        return None
    ctx.last_scan = r
    return r


class WachtOpVision(State):
    """Ask the vision Pi to count the plate and wait for the result."""

    name = "WACHT_OP_VISION"
    targets = frozenset({"PICKLIJST"})

    def entry(self, ctx):
        request_scan(ctx)

    def do(self, ctx, t):
        if poll_scan(ctx, t) is not None:
            return "PICKLIJST"
        return None
