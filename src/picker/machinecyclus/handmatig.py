"""Toestand HANDMATIG: de machine bedienen met de knoppen van de HMI (0x 31-44).

Dit vervangt de losse testprogramma's voor het bedienen via de HMI:
    x/y heen en terug   (stappenmotor, zoals picker/stepper)
    z-as heen en terug  (lucht: main klep + klep 1, zoals picker/kleppen)
    trilplaat aan       (trilmotor, zoals picker/stepper/trilmotor.py)
    magneet aan         (zoals picker/magneet, nog zonder PWM-sterkte)
    trilplaat op, zakjessealer sluiten
De losse testprogramma's blijven bestaan voor testen zonder HMI.

In en uit:
    IDLE --een handmatig-knop op de HMI--> HANDMATIG
    HANDMATIG --"homeing uitvoeren" (0x 44)--> NAAR_HOME --> IDLE
    Na handmatig verplaatsen weet de machine niet meer waar de assen staan,
    daarom gaat hij altijd via homen terug. Stop, fout en noodstop werken hier
    gewoon (bewaking.py).

Elke knop werkt zolang hij op 1 staat. Een HMI-knop die je ingedrukt houdt
en een HMI-schakelaar (aan/uit) werken dus allebei.

Veiligheid (bewegingsruimte beperken):
    - x en y bewegen alleen als de z-as boven is
    - "terug" stopt bij de eindschakelaar
    - de trilplaat kantelt alleen als de z-as boven is
"""

from __future__ import annotations

import logging

from picker.context import CyclusData

from . import instellingen as ins
from .onderdelen import assen, grijper, lamp, sealer, trilplaat

log = logging.getLogger("picker.machinecyclus.handmatig")

# Knoppen waarmee je vanuit IDLE in HANDMATIG komt.
KNOPPEN = (
    "x_heen", "x_terug", "y_heen", "y_terug", "z_heen", "z_terug",
    "trilplaat_aan", "magneet_aan", "trilplaat_op", "sealer_sluiten",
    "ballon_uitblazen", "ballon_vacuum",
)

# Knoppen die er wel zijn op de HMI, maar nog niet zijn aangesloten.
NIET_AANGESLOTEN = ("ballon_uitblazen", "ballon_vacuum")


# =============================================================================
#  HULPFUNCTIES
# =============================================================================

def knop(ctx, naam: str) -> bool:
    return ctx.hmi is not None and ctx.hmi.coil(naam)


def handmatig_gevraagd(ctx) -> bool:
    """Staat er een handmatig-knop op de HMI aan?"""
    return any(knop(ctx, k) for k in KNOPPEN)


def richting(ctx, heen: str, terug: str) -> int:
    """+1 heen, -1 terug, 0 stil (ook als allebei ingedrukt)."""
    return int(knop(ctx, heen)) - int(knop(ctx, terug))


def snelheid_procent(ctx, naam: str) -> float:
    """Snelheid van de as in % uit de monteursinstellingen (4x 101 / 102)."""
    procent = ctx.hmi.holding(f"snelheid_{naam}") if ctx.hmi is not None else 0
    return min(100, procent) if procent else ins.JOG_STANDAARD_PROCENT


def meld_een_keer(ctx, tekst: str) -> None:
    """Zet een melding één keer in het log (niet elke cyclus opnieuw)."""
    if tekst not in ctx.cyclus.meldingen:
        ctx.cyclus.meldingen.add(tekst)
        log.warning(tekst)


# =============================================================================
#  PER ONDERDEEL
# =============================================================================

def bedien_assen(ctx) -> None:
    """x en y: stappenmotoren. Alleen als de z-as boven is."""
    for naam in ("x", "y"):
        r = richting(ctx, f"{naam}_heen", f"{naam}_terug")
        if r and assen.as_van(ctx, naam) is None:
            meld_een_keer(ctx, f"{naam}-as is niet aangesloten (staat niet in io_map.toml)")
            continue
        if r and not grijper.is_boven(ctx):
            meld_een_keer(ctx, f"{naam}-as beweegt niet: z-as is niet boven")
            r = 0
        assen.verplaats(ctx, naam, r, snelheid_procent(ctx, naam))


def bedien_z_as(ctx) -> None:
    """z-as: lucht. Heen = omlaag, terug = omhoog; hij blijft staan waar hij is."""
    if knop(ctx, "z_heen") and not knop(ctx, "z_terug"):
        grijper.lucht_aan(ctx)
        grijper.omlaag(ctx)
    elif knop(ctx, "z_terug"):
        grijper.lucht_aan(ctx)
        grijper.omhoog(ctx)
    # TODO: "tot max ingestelde druk" (4x 103): drukregeling is nog niet aangesloten.


def bedien_trilplaat(ctx) -> None:
    if knop(ctx, "trilplaat_aan"):
        trilplaat.trillen_aan(ctx)
    else:
        trilplaat.trillen_uit(ctx)

    if knop(ctx, "trilplaat_op"):
        if grijper.is_boven(ctx):
            trilplaat.kantelen(ctx)
        else:
            meld_een_keer(ctx, "trilplaat kantelt niet: z-as is niet boven")
    else:
        trilplaat.terugkantelen(ctx)


def bedien_magneet(ctx) -> None:
    if knop(ctx, "magneet_aan"):
        grijper.magneet_aan(ctx)
    else:
        grijper.magneet_uit(ctx)


def bedien_sealer(ctx) -> None:
    if knop(ctx, "sealer_sluiten"):
        sealer.seal_aan(ctx)
    else:
        sealer.seal_uit(ctx)


def niet_aangesloten(ctx) -> None:
    for k in NIET_AANGESLOTEN:
        if knop(ctx, k):
            meld_een_keer(ctx, f"HMI-knop {k}: nog niet aangesloten")
    if ctx.hmi is not None and ctx.hmi.neem_puls("wisselsysteem_loskoppelen"):
        log.warning("HMI-knop wisselsysteem_loskoppelen: nog niet aangesloten")


def alles_uit(ctx) -> None:
    assen.stop_alle(ctx)
    trilplaat.trillen_uit(ctx)
    trilplaat.terugkantelen(ctx)
    grijper.magneet_uit(ctx)
    sealer.seal_uit(ctx)


# =============================================================================
#  DE TOESTAND
# =============================================================================

def entry_handmatig(ctx) -> None:
    ctx.cyclus = CyclusData()
    if ctx.hmi is not None:
        ctx.hmi.neem_puls("homeing_uitvoeren")  # een oude druk telt niet
    lamp.bezig(ctx)
    log.info("handmatig bedienen via de HMI; terug met 'homeing uitvoeren'")


def do_handmatig(ctx, t):
    if ctx.hmi is not None and ctx.hmi.neem_puls("homeing_uitvoeren"):
        return "NAAR_HOME"
    bedien_assen(ctx)
    bedien_z_as(ctx)
    bedien_trilplaat(ctx)
    bedien_magneet(ctx)
    bedien_sealer(ctx)
    niet_aangesloten(ctx)
    return None


def exit_handmatig(ctx) -> None:
    alles_uit(ctx)
