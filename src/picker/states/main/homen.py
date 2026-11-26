from picker.engine import State


class Homen(State):
    """Home X/Y on the endstops. Z is pneumatic: just send it up."""

    name = "HOMEN"
    targets = frozenset({"GEREED"})

    def entry(self, ctx):
        ctx.devices.light.show(red=False, yellow=True, green=False)
        ctx.devices.zaxis.up()
        ctx.devices.gantry.home()  # TODO: real homing sequence

    def do(self, ctx, t):
        if ctx.devices.gantry.is_homed():
            return "GEREED"
        return None
