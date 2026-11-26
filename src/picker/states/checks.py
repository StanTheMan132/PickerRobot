"""Global checks: run by the engine before the current state, every cycle.

Listed in priority order (first = highest). See picker.engine.StateMachine.
"""

from picker.engine import GlobalCheck


def estop_active(ctx) -> bool:
    """E-stop safety relay feedback contact is open."""
    return not ctx.signals.inp("estop_ok")


def fault_active(ctx) -> bool:
    return ctx.fault is not None


def stop_requested(ctx) -> bool:
    return ctx.cmd.stop


def bag_rejected(ctx) -> bool:
    """The main machine aborted the bag: feed a new one."""
    return ctx.bag_reject


MAIN_CHECKS = [
    GlobalCheck("NOODSTOP", estop_active),
    GlobalCheck("FOUT", fault_active),
    GlobalCheck("GESTOPT", stop_requested),
]

BAG_CHECKS = [
    GlobalCheck("ZAK_NOODSTOP", estop_active),
    GlobalCheck("ZAK_FOUT", fault_active),
    GlobalCheck("ZAK_AANVOEREN", bag_rejected),
]
