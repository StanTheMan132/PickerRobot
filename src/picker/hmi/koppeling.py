"""Koppeling HMI <-> machine: elke cyclus commando's lezen en status schrijven.

    lees_commandos(ctx)            begin van de cyclus: knoppen van de HMI -> ctx
    lees_recept(bank)              in RECEPT_INVOEREN: recept uit de 4x-registers
    schrijf_status(ctx, toestand)  eind van de cyclus: status -> 1x/3x-registers
    tijd_instelling(ctx, naam, s)  een tijd van de monteur, of de standaard uit instellingen.py

ctx.hmi is de Registerbank (None = geen HMI).
"""

from __future__ import annotations

import logging
import time

from picker.recipes import MAX_COUNT, Recipe, RecipeItem

from . import instellingen as ins
from .geheugen import Registerbank
from .registers import AANTAL_BAKKEN

log = logging.getLogger("picker.hmi")

# Toestanden van de machinecyclus waarin het vulproces bezig is.
PRODUCEREN = {
    "NAAR_ONDERDEEL", "ONDERDEEL_OPPAKKEN", "NAAR_TRILPLAAT", "ONDERDEEL_LOSLATEN",
    "TRILPLAAT_TRILLEN", "VISION_TELLEN", "TRILPLAAT_KANTELEN", "ZAKJE_SEALEN", "ORDER_BIJWERKEN",
}


# =============================================================================
#  COMMANDO'S  (0x, HMI -> PLC)
# =============================================================================

def lees_commandos(ctx) -> None:
    """Zet de puls-commando's van de HMI in ctx. Fysieke knoppen blijven ook werken."""
    bank: Registerbank = ctx.hmi
    if bank.neem_puls("vulproces_starten"):
        ctx.cmd.start = True
    if bank.neem_puls("reset"):
        ctx.cmd.reset = True
    # Pauzeren en stoppen gebeuren pas als het zakje af is (in ORDER_BIJWERKEN);
    # daarom onthouden tot dan.
    if bank.neem_puls("vulproces_pauzeren"):
        ctx.cyclus.pauze_gevraagd = True
        log.info("HMI: pauzeren na dit zakje")
    if bank.neem_puls("vulproces_stoppen"):
        ctx.cyclus.stop_na_zakje = True
        log.info("HMI: stoppen na dit zakje")
    # Handmatig aansturen (31-44): leest de toestand HANDMATIG zelf (machinecyclus/handmatig.py).
    # TODO: rol wisselen (11-13), testen nieuw onderdeel (21-22): nog geen toestand voor.


# =============================================================================
#  RECEPT  (4x, HMI -> PLC)
# =============================================================================

def lees_recept(bank: Registerbank) -> Recipe | None:
    """Maak een recept van de waarden op de HMI. None als het niet klopt.

    Elke bak met een aantal > 0 is een onderdeel. Fouten in lengte of aantal
    zakjes gaan naar de 3x-registers fout_lengte_zakje / fout_aantal_zakjes.
    """
    zakjes = bank.holding("aantal_zakjes")
    lengte = bank.holding("lengte_zakje")
    bank.zet_input("fout_aantal_zakjes", zakjes < 1)
    bank.zet_input("fout_lengte_zakje", lengte < 1)

    items = []
    goed = zakjes >= 1 and lengte >= 1
    for b in range(1, AANTAL_BAKKEN + 1):
        aantal = bank.holding(f"aantal_bak_{b}")
        if aantal == 0:
            continue
        kracht = bank.holding(f"magneetkracht_bak_{b}")
        if aantal > MAX_COUNT or kracht > 100:
            log.warning("HMI-recept bak %d: aantal %d (max %d), magneetkracht %d %% (max 100)",
                        b, aantal, MAX_COUNT, kracht)
            goed = False
            continue
        triltijd = bank.holding(f"triltijd_bak_{b}")
        items.append(RecipeItem(
            part_type=f"bak_{b}",
            count=aantal,
            bin=b,
            vision_profile=f"bak_{b}",  # TODO: welk vision-profiel hoort bij welke bak?
            gripper_type=bank.holding(f"grijpertype_bak_{b}"),
            magnet_percent=kracht or 100,  # 0 = niet ingevuld -> vol
            vibrate_s=triltijd * ins.TIJD_EENHEID_S if triltijd else None,
        ))

    if not items:
        log.warning("HMI-recept: geen enkele bak heeft een aantal")
        goed = False
    if not goed:
        return None
    return Recipe(name="HMI", items=tuple(items), bags=zakjes, bag_length_mm=lengte)


def tijd_instelling(ctx, naam: str, standaard_s: float) -> float:
    """Een tijd uit de monteursinstellingen (4x), of standaard_s als die 0 is of er geen HMI is."""
    if ctx.hmi is None:
        return standaard_s
    waarde = ctx.hmi.holding(naam)
    return waarde * ins.TIJD_EENHEID_S if waarde else standaard_s


# =============================================================================
#  STATUS  (1x en 3x, PLC -> HMI)
# =============================================================================

def schrijf_status(ctx, toestand: str, nu: float | None = None) -> None:
    bank: Registerbank = ctx.hmi
    nu = time.monotonic() if nu is None else nu
    bezig = toestand in PRODUCEREN

    # 1x
    bank.zet_discrete("vulprogramma_bezig", bezig)
    bank.zet_discrete("zakje_onder_trechter", ctx.devices.bagger.bag_present())
    bank.zet_discrete("homeing_bezig", toestand == "NAAR_HOME")
    bank.zet_discrete("noodstop_ingedrukt", not ctx.signals.inp("estop_ok"))
    bank.zet_discrete("error_aanwezig", ctx.fault is not None)
    bank.zet_discrete("basisstand", toestand == "IDLE")
    # TODO: test_oppakken_bezig, test_trillen_bezig: als die tests er zijn.
    # TODO: z_binnen_bereik_trilplaat, z_buiten_bereik: welke sensoren?

    # 3x
    if bezig and ctx.cyclus.start_tijd is not None:
        minuten = int((nu - ctx.cyclus.start_tijd) // 60)
    else:
        minuten = 0
    bank.zet_input("tijd_bezig_uren", minuten // 60)
    bank.zet_input("tijd_bezig_minuten", minuten % 60)
    te_gaan = ctx.recipe.bags - ctx.cyclus.n if (bezig and ctx.recipe) else 0
    bank.zet_input("zakjes_te_gaan", te_gaan)
    # TODO: grijpertype_op_z: welke sensor meldt welke grijper er op de z-as zit?
