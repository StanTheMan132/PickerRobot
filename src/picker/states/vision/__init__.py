"""Vision module (RevPi side): sends a SCAN to the vision Pi and waits for RESULT.

Other machines ask for a scan by setting ``ctx.scan_request = <profile>``;
the result lands in ``ctx.last_scan``. Only an OK result with the matching
request-id is accepted; anything else is a fault.

    VISION_WACHT --scan_request--> VISION_SCAN --OK result--> VISION_WACHT
    any --fault--> VISION_WACHT
"""

import time

from picker.engine import StateMachine
from picker.states.checks import VISION_CHECKS

from .scan import VisionScan
from .wacht import VisionWacht

STATES = [VisionWacht, VisionScan]


def build_vision(clock=time.monotonic) -> StateMachine:
    return StateMachine("vision", [cls() for cls in STATES], "VISION_WACHT", VISION_CHECKS, clock)
