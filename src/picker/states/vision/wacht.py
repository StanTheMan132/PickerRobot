from picker.engine import State


class VisionWacht(State):
    """Idle until another machine sets ctx.scan_request."""

    name = "VISION_WACHT"
    targets = frozenset({"VISION_SCAN"})

    def do(self, ctx, t):
        if ctx.scan_request and ctx.fault is None:
            return "VISION_SCAN"
        return None
