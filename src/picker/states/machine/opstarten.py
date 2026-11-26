from picker.engine import State


class Opstarten(State):
    """Turn on: every output to its safe state, then initialise.

    Also entered after a reset from NOODSTOP or FOUT.
    """

    name = "OPSTARTEN"
    targets = frozenset({"GEREED"})

    def entry(self, ctx):
        ctx.devices.safe_off()
        ctx.devices.light.show(red=False, yellow=True, green=False)
        # TODO: self-test (air pressure, vision Pi reachable, drivers ready) and homing

    def do(self, ctx, t):
        # TODO: wait for initialisation to finish, e.g. ctx.devices.gantry.is_homed()
        return "GEREED"
