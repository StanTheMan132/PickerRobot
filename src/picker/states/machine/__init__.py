"""Main machine skeleton.

Example flow (first version, the real STM is not final):

    OPSTARTEN --init done--> GEREED --start--> ACTIEF --stop--> GEREED
    any --E-stop--> NOODSTOP --reset [contact ok]--> OPSTARTEN (or FOUT if a fault is active)
    any --fault--> FOUT --reset [cause gone]--> OPSTARTEN

Add a state: new file with a State subclass, add it to STATES, list its
targets. The engine rejects transitions to states that aren't listed.
"""

import time

from picker.engine import StateMachine
from picker.states.checks import MACHINE_CHECKS

from .actief import Actief
from .fout import Fout
from .gereed import Gereed
from .noodstop import Noodstop
from .opstarten import Opstarten

STATES = [Opstarten, Gereed, Actief, Noodstop, Fout]


def build_machine(clock=time.monotonic) -> StateMachine:
    return StateMachine("machine", [cls() for cls in STATES], "OPSTARTEN", MACHINE_CHECKS, clock)
