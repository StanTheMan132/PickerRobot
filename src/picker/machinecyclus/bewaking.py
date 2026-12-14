"""Stop, fout en noodstop: vanuit elke toestand naar GESTOPT (zie de STM, onderaan).

De engine controleert dit elke cyclus vóór de huidige toestand.
"""

from __future__ import annotations

from picker.engine import GlobalCheck


def noodstop_ingedrukt(ctx) -> bool:
    """Het terugmeldcontact van het noodstoprelais is open."""
    return not ctx.signals.inp("estop_ok")


def moet_stoppen(ctx) -> bool:
    """stop, fout(code) of noodstop"""
    return ctx.cmd.stop or ctx.fault is not None or noodstop_ingedrukt(ctx)


def veilig_en_oorzaak_weg(ctx) -> bool:
    """Guard van reset: noodstop eruit en de oorzaak van de fout is weg."""
    oorzaak_er_nog = ctx.fault is not None and ctx.fault.still_active(ctx)
    return not noodstop_ingedrukt(ctx) and not oorzaak_er_nog


CHECKS = [GlobalCheck("GESTOPT", moet_stoppen)]
