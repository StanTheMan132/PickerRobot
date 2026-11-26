"""Bag machine: feed, open, wait for filling, seal (spec 5.4).

Runs in the same cycle as the main machine. Hand-off flags in Context:
``bag_ready`` (set/cleared here) and ``bag_filled`` (set by main, cleared here).
"""

import time

from picker.engine import StateMachine
from picker.states.checks import BAG_CHECKS

from .sealen import Sealen
from .wacht_op_vulling import WachtOpVulling
from .zak_aanvoeren import ZakAanvoeren
from .zak_fout import ZakFout
from .zak_noodstop import ZakNoodstop
from .zak_openen import ZakOpenen

STATES = [ZakAanvoeren, ZakOpenen, WachtOpVulling, Sealen, ZakNoodstop, ZakFout]


def build_bag_machine(clock=time.monotonic) -> StateMachine:
    return StateMachine("bag", [cls() for cls in STATES], "ZAK_AANVOEREN", BAG_CHECKS, clock)
