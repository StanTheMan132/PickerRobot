"""Global checks: run by the engine before the current state, every cycle.

Listed in priority order (first = highest). A machine already in the target
of a higher check is not pulled out by a lower one (see picker.engine).
"""

from picker.engine import GlobalCheck


def estop_active(ctx) -> bool:
    """E-stop safety relay feedback contact is open."""
    return not ctx.signals.inp("estop_ok")


def fault_active(ctx) -> bool:
    return ctx.fault is not None


MACHINE_CHECKS = [
    GlobalCheck("NOODSTOP", estop_active),
    GlobalCheck("FOUT", fault_active),
]

VISION_CHECKS = [
    GlobalCheck("VISION_WACHT", fault_active),  # a fault anywhere aborts a running scan
]

BAG_CHECKS = [
    GlobalCheck("ZAK_NOODSTOP", estop_active),
    GlobalCheck("ZAK_FOUT", fault_active),
]
