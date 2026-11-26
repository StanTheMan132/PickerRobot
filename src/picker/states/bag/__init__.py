"""Bag module skeleton: runs next to the main machine in the same cycle.

    ZAK_WACHT  (TODO: feed, open, fill, seal states)
    any --E-stop--> ZAK_NOODSTOP --reset [contact ok]--> ZAK_WACHT (or ZAK_FOUT if a fault is active)
    any --fault--> ZAK_FOUT --fault cleared--> ZAK_WACHT
"""

import time

from picker.engine import StateMachine
from picker.states.checks import BAG_CHECKS

from .fout import ZakFout
from .noodstop import ZakNoodstop
from .wacht import ZakWacht

STATES = [ZakWacht, ZakNoodstop, ZakFout]


def build_bag(clock=time.monotonic) -> StateMachine:
    return StateMachine("bag", [cls() for cls in STATES], "ZAK_WACHT", BAG_CHECKS, clock)
