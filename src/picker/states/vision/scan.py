from picker.engine import State


class VisionScan(State):
    """SCAN sent; wait for the matching RESULT or time out."""

    name = "VISION_SCAN"
    targets = frozenset({"VISION_WACHT"})

    def entry(self, ctx):
        ctx.last_scan = None
        ctx.request_id = ctx.vision.request_scan(0, ctx.scan_request)  # TODO: round-id
        ctx.scan_request = None

    def do(self, ctx, t):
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
        return "VISION_WACHT"
