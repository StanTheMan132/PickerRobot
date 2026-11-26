"""Main machine: dosing per part type, then tilting into the bag (spec 5.3)."""

import time

from picker.engine import StateMachine
from picker.states.checks import MAIN_CHECKS

from .bijvoeren import Bijvoeren
from .fout import Fout
from .gereed import Gereed
from .gestopt import Gestopt
from .homen import Homen
from .kiepen import Kiepen
from .nacontrole import Nacontrole
from .noodstop import Noodstop
from .oppakken import Oppakken
from .opstarten import Opstarten
from .picklijst import Picklijst
from .uitdempen import Uitdempen
from .verspreiden import Verspreiden
from .wacht_op_vision import WachtOpVision

STATES = [
    Opstarten, Homen, Gereed, Bijvoeren, Verspreiden, Uitdempen, WachtOpVision,
    Picklijst, Oppakken, Nacontrole, Kiepen, Noodstop, Fout, Gestopt,
]


def build_main_machine(clock=time.monotonic) -> StateMachine:
    return StateMachine("main", [cls() for cls in STATES], "OPSTARTEN", MAIN_CHECKS, clock)
