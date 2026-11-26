from picker.engine import State

SETTLE_TIME_S = 1.0  # TODO: from config


class Uitdempen(State):
    """Let the plate come to rest and park the gripper out of the camera view."""

    name = "UITDEMPEN"
    targets = frozenset({"WACHT_OP_VISION"})

    def entry(self, ctx):
        ctx.devices.gantry.park()

    def do(self, ctx, t):
        if t >= SETTLE_TIME_S and ctx.devices.gantry.is_done():
            return "WACHT_OP_VISION"
        return None
