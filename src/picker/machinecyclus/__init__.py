"""Machinecyclus van het pick-and-place systeem (stm_machinecyclus).

    (begin) -> NAAR_HOME --homeBereikt--> IDLE --invoerRecept--> RECEPT_INVOEREN
    RECEPT_INVOEREN --okOfStartKnop [receptGeldig] / i := 0; n := 0--> NAAR_ONDERDEEL

    Produceren:
    NAAR_ONDERDEEL --positieBereikt--> ONDERDEEL_OPPAKKEN --opgepakt--> NAAR_TRILPLAAT
    --bovenTrilplaat--> ONDERDEEL_LOSLATEN --losgelaten--> TRILPLAAT_TRILLEN
    --[trilduur verstreken]--> VISION_TELLEN
        --[aantal fout]--> NAAR_ONDERDEEL
        --[aantal juist]--> TRILPLAAT_KANTELEN
            --[meer onderdelen] / i := i + 1--> NAAR_ONDERDEEL
            --[laatste onderdeel]--> ZAKJE_SEALEN --zakGesealed--> ORDER_BIJWERKEN
                --gereed [n < N] / i := 0--> NAAR_ONDERDEEL
                --gereed [n = N]--> IDLE

    Handmatig (niet in het STM-diagram, zie handmatig.py):
    IDLE --handmatig-knop op de HMI--> HANDMATIG --homeing uitvoeren--> NAAR_HOME

    Elke toestand --stop, fout(code), noodstop--> GESTOPT
    GESTOPT --reset [veilig en oorzaak weg]--> NAAR_HOME

Waar staat wat:
    instellingen.py   tijden, posities, max. pogingen   <- hier pas je getallen aan
    toestanden.py     wat elke toestand doet (entry/do/exit-functies)
    handmatig.py      de toestand HANDMATIG: bedienen met de knoppen van de HMI
    bewaking.py       stop/fout/noodstop en de guard van reset
    recept.py         recept laden en controleren, onderdeel[i], N
    onderdelen/       per onderdeel van de machine de functies (assen, grijper, ...)

Hieronder staat de tabel met toestanden en hun toegestane overgangen. Een
toestand mag alleen naar een toestand uit zijn lijstje; anders stopt de engine
met een fout. Zo blijft de code gelijk aan het STM.
"""

from __future__ import annotations

import time

from picker.engine import FunctionState, StateMachine

from . import handmatig as H
from . import toestanden as T
from .bewaking import CHECKS

BEGIN = "NAAR_HOME"


def maak_toestanden() -> list[FunctionState]:
    return [
        # Operationeel
        FunctionState("NAAR_HOME", {"IDLE"}, T.do_naar_home, T.entry_naar_home),
        FunctionState("IDLE", {"RECEPT_INVOEREN", "HANDMATIG"}, T.do_idle, T.entry_idle),
        FunctionState("HANDMATIG", {"NAAR_HOME"}, H.do_handmatig, H.entry_handmatig, H.exit_handmatig),
        FunctionState("RECEPT_INVOEREN", {"NAAR_ONDERDEEL"}, T.do_recept_invoeren, T.entry_recept_invoeren),
        # Produceren
        FunctionState("NAAR_ONDERDEEL", {"ONDERDEEL_OPPAKKEN"}, T.do_naar_onderdeel, T.entry_naar_onderdeel),
        FunctionState("ONDERDEEL_OPPAKKEN", {"NAAR_TRILPLAAT"}, T.do_onderdeel_oppakken, T.entry_onderdeel_oppakken),
        FunctionState("NAAR_TRILPLAAT", {"ONDERDEEL_LOSLATEN"}, T.do_naar_trilplaat, T.entry_naar_trilplaat),
        FunctionState("ONDERDEEL_LOSLATEN", {"TRILPLAAT_TRILLEN"}, T.do_onderdeel_loslaten, T.entry_onderdeel_loslaten),
        FunctionState("TRILPLAAT_TRILLEN", {"VISION_TELLEN"},
                      T.do_trilplaat_trillen, T.entry_trilplaat_trillen, T.exit_trilplaat_trillen),
        FunctionState("VISION_TELLEN", {"TRILPLAAT_KANTELEN", "NAAR_ONDERDEEL"},
                      T.do_vision_tellen, T.entry_vision_tellen),
        FunctionState("TRILPLAAT_KANTELEN", {"NAAR_ONDERDEEL", "ZAKJE_SEALEN"},
                      T.do_trilplaat_kantelen, T.entry_trilplaat_kantelen),
        FunctionState("ZAKJE_SEALEN", {"ORDER_BIJWERKEN"},
                      T.do_zakje_sealen, T.entry_zakje_sealen, T.exit_zakje_sealen),
        FunctionState("ORDER_BIJWERKEN", {"NAAR_ONDERDEEL", "IDLE"}, T.do_order_bijwerken, T.entry_order_bijwerken),
        # Gestopt en geblokkeerd
        FunctionState("GESTOPT", {"NAAR_HOME"}, T.do_gestopt, T.entry_gestopt),
    ]


def build_machinecyclus(clock=time.monotonic) -> StateMachine:
    return StateMachine("machinecyclus", maak_toestanden(), BEGIN, CHECKS, clock)
