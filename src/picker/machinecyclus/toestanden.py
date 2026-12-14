"""De toestanden van de machinecyclus, als functies. Volgt stm_machinecyclus.

Elke toestand heeft (een deel van) deze functies:
    entry_<naam>(ctx)      één keer bij binnenkomst
    do_<naam>(ctx, t)      elke cyclus; t = seconden in deze toestand.
                           Geeft de naam van de volgende toestand terug, of None om te blijven.
    exit_<naam>(ctx)       één keer bij het verlaten

Geen enkele functie mag wachten (geen sleep, geen lus): de engine roept ze
elke cyclus (50 ms) opnieuw aan. Stappen binnen een toestand (omlaag ->
grijpen -> omhoog) staan in ctx.cyclus.stap.

Stop, fout en noodstop staan niet hier maar in bewaking.py: die gelden in elke toestand.
"""

from __future__ import annotations

import logging
import time

from picker.context import CyclusData
from picker.hmi.koppeling import tijd_instelling

from . import instellingen as ins
from .bewaking import veilig_en_oorzaak_weg
from .handmatig import handmatig_gevraagd
from .onderdelen import assen, grijper, lamp, sealer, trilplaat, vision
from .recept import (
    aantal_zakjes,
    huidig_onderdeel,
    laad_recept,
    laatste_onderdeel,
    positie_van,
    recept_geldig,
    triltijd,
)

log = logging.getLogger("picker.machinecyclus")


# =============================================================================
#  HULPFUNCTIES
# =============================================================================

def nieuwe_stap(ctx, stap: str, t: float) -> None:
    ctx.cyclus.stap = stap
    ctx.cyclus.stap_start = t


def tijd_in_stap(ctx, t: float) -> float:
    return t - ctx.cyclus.stap_start


def fout_na(ctx, tijd: float, max_tijd: float, code: str, tekst: str) -> None:
    """Geef fout(code) als iets langer duurt dan max_tijd. Bewaking.py stopt dan de machine."""
    if tijd > max_tijd:
        ctx.raise_fault(code, f"{tekst} (na {max_tijd:g} s)")


# =============================================================================
#  OPERATIONEEL
# =============================================================================

# --- Naar home -------------------------------------------------------------

def entry_naar_home(ctx) -> None:
    lamp.bezig(ctx)
    grijper.magneet_uit(ctx)
    grijper.lucht_aan(ctx)
    grijper.omhoog(ctx)
    trilplaat.trillen_uit(ctx)
    trilplaat.terugkantelen(ctx)
    assen.naar_home(ctx)


def do_naar_home(ctx, t):
    if assen.home_bereikt(ctx) and grijper.is_boven(ctx):  # homeBereikt
        return "IDLE"
    fout_na(ctx, t, ins.HOME_TIMEOUT, "HOME_TIMEOUT", "assen niet op de homepositie")
    return None


# --- Idle ------------------------------------------------------------------

def entry_idle(ctx) -> None:
    lamp.gereed(ctx)
    log.info("wacht op recept: start op de HMI of met de startknop")


def do_idle(ctx, t):
    if ctx.cmd.start:  # invoerRecept: "vulproces starten" op de HMI, of de startknop
        return "RECEPT_INVOEREN"
    if handmatig_gevraagd(ctx):  # een handmatig-knop op de HMI (zie handmatig.py)
        return "HANDMATIG"
    return None


# --- Recept invoeren -------------------------------------------------------

# Dezelfde startdruk die hier naartoe leidde, telt ook als okOfStartKnop:
# de operator vult alles in op de HMI en drukt één keer op "vulproces starten".
# Klopt het recept niet, dan blijft de machine hier en wacht op een nieuwe start.

def entry_recept_invoeren(ctx) -> None:
    nieuwe_stap(ctx, "controleren", 0.0)


def do_recept_invoeren(ctx, t):
    if ctx.cyclus.stap != "controleren" and not ctx.cmd.start:  # okOfStartKnop
        return None
    ctx.recipe = laad_recept(ctx)  # opnieuw inlezen, zodat een aangepast recept meteen telt
    if not recept_geldig(ctx.recipe):  # [receptGeldig]
        log.warning("recept ongeldig: pas het aan en druk opnieuw op start")
        nieuwe_stap(ctx, "wachten", t)
        return None
    start_produceren(ctx)  # / i := 0; n := 0
    return "NAAR_ONDERDEEL"


def start_produceren(ctx) -> None:
    ctx.cyclus = CyclusData(start_tijd=time.monotonic())
    lamp.produceren(ctx)
    log.info("produceren: recept %s, %d zakjes", ctx.recipe.name, aantal_zakjes(ctx))


# =============================================================================
#  PRODUCEREN
# =============================================================================

# --- Naar onderdeel --------------------------------------------------------

def entry_naar_onderdeel(ctx) -> None:
    onderdeel = huidig_onderdeel(ctx)
    log.info("zakje %d, onderdeel %d: %s uit bak %d",
             ctx.cyclus.n + 1, ctx.cyclus.i + 1, onderdeel.part_type, onderdeel.bin)
    assen.naar_positie(ctx, positie_van(onderdeel))


def do_naar_onderdeel(ctx, t):
    if assen.positie_bereikt(ctx):  # positieBereikt
        return "ONDERDEEL_OPPAKKEN"
    fout_na(ctx, t, ins.BEWEGING_TIMEOUT, "BEWEGING_TIMEOUT", "bak niet bereikt")
    return None


# --- Onderdeel oppakken: omlaag -> grijpen -> omhoog -----------------------

def entry_onderdeel_oppakken(ctx) -> None:
    nieuwe_stap(ctx, "omlaag", 0.0)
    grijper.omlaag(ctx)


def do_onderdeel_oppakken(ctx, t):
    stap = ctx.cyclus.stap
    if stap == "omlaag":
        if grijper.is_onder(ctx):
            grijper.magneet_aan(ctx, huidig_onderdeel(ctx).magnet_percent)
            nieuwe_stap(ctx, "grijpen", t)
        else:
            fout_na(ctx, tijd_in_stap(ctx, t), ins.Z_TIMEOUT, "Z_TIMEOUT", "grijper niet onder")
    elif stap == "grijpen":
        if tijd_in_stap(ctx, t) >= ins.GRIJP_TIJD:
            grijper.omhoog(ctx)
            nieuwe_stap(ctx, "omhoog", t)
    elif stap == "omhoog":
        if grijper.is_boven(ctx):  # opgepakt
            return "NAAR_TRILPLAAT"
        fout_na(ctx, tijd_in_stap(ctx, t), ins.Z_TIMEOUT, "Z_TIMEOUT", "grijper niet boven")
    return None


# --- Naar trilplaat --------------------------------------------------------

def entry_naar_trilplaat(ctx) -> None:
    assen.naar_positie(ctx, ins.TRILPLAAT_POSITIE)


def do_naar_trilplaat(ctx, t):
    if assen.positie_bereikt(ctx):  # bovenTrilplaat
        return "ONDERDEEL_LOSLATEN"
    fout_na(ctx, t, ins.BEWEGING_TIMEOUT, "BEWEGING_TIMEOUT", "trilplaat niet bereikt")
    return None


# --- Onderdeel loslaten ----------------------------------------------------

def entry_onderdeel_loslaten(ctx) -> None:
    grijper.magneet_uit(ctx)


def do_onderdeel_loslaten(ctx, t):
    if t >= ins.LOSLAAT_TIJD:  # losgelaten
        return "TRILPLAAT_TRILLEN"
    return None


# --- Trilplaat trillen -----------------------------------------------------

def entry_trilplaat_trillen(ctx) -> None:
    trilplaat.trillen_aan(ctx)


def do_trilplaat_trillen(ctx, t):
    if t >= triltijd(huidig_onderdeel(ctx)):  # [trilduur verstreken]
        return "VISION_TELLEN"
    return None


def exit_trilplaat_trillen(ctx) -> None:
    trilplaat.trillen_uit(ctx)


# --- Vision tellen ---------------------------------------------------------

def entry_vision_tellen(ctx) -> None:
    # TODO: portaal eerst uit het beeld van de camera (assen parkeren)?
    vision.start_telling(ctx, huidig_onderdeel(ctx).vision_profile)


def do_vision_tellen(ctx, t):
    onderdeel = huidig_onderdeel(ctx)
    aantal = vision.lees_telling(ctx, onderdeel.vision_profile)
    if aantal is None:
        fout_na(ctx, t, vision.timeout(ctx), "VISION_TIMEOUT", "geen antwoord van vision")
        return None

    if aantal == onderdeel.count:  # [aantal juist]
        log.info("%s: %d geteld, juist", onderdeel.part_type, aantal)
        return "TRILPLAAT_KANTELEN"

    # [aantal fout]: opnieuw pakken.
    # TODO: bij te VEEL onderdelen helpt opnieuw pakken niet; daar moet nog een oplossing voor komen.
    ctx.cyclus.pogingen += 1
    log.warning("%s: %d geteld, %d nodig (poging %d)",
                onderdeel.part_type, aantal, onderdeel.count, ctx.cyclus.pogingen)
    if ctx.cyclus.pogingen >= ins.MAX_POGINGEN:
        ctx.raise_fault("AANTAL_FOUT", f"{onderdeel.part_type}: na {ins.MAX_POGINGEN} pogingen niet juist")
        return None
    return "NAAR_ONDERDEEL"


# --- Trilplaat kantelen: kantelen -> terug ---------------------------------

def entry_trilplaat_kantelen(ctx) -> None:
    nieuwe_stap(ctx, "kantelen", 0.0)
    trilplaat.kantelen(ctx)


def do_trilplaat_kantelen(ctx, t):
    if ctx.cyclus.stap == "kantelen":
        if tijd_in_stap(ctx, t) >= tijd_instelling(ctx, "tijd_kiepen_trilplaat", ins.KANTEL_TIJD):
            trilplaat.terugkantelen(ctx)
            nieuwe_stap(ctx, "terug", t)
        return None

    if not trilplaat.is_vlak(ctx):
        fout_na(ctx, tijd_in_stap(ctx, t), ins.KANTEL_TIMEOUT, "KANTEL_TIMEOUT", "trilplaat niet vlak")
        return None
    if laatste_onderdeel(ctx):  # [laatste onderdeel]
        return "ZAKJE_SEALEN"
    volgend_onderdeel(ctx)  # [meer onderdelen] / i := i + 1
    return "NAAR_ONDERDEEL"


def volgend_onderdeel(ctx) -> None:
    ctx.cyclus.i += 1
    ctx.cyclus.pogingen = 0


# --- Zakje sealen ----------------------------------------------------------

def entry_zakje_sealen(ctx) -> None:
    sealer.seal_aan(ctx)


def do_zakje_sealen(ctx, t):
    if t >= tijd_instelling(ctx, "tijd_dichtdrukken_zakje", ins.SEAL_TIJD):  # zakGesealed
        return "ORDER_BIJWERKEN"
    return None


def exit_zakje_sealen(ctx) -> None:
    sealer.seal_uit(ctx)


# --- Order bijwerken -------------------------------------------------------

def entry_order_bijwerken(ctx) -> None:
    ctx.cyclus.n += 1  # n := n + 1
    log.info("zakje %d van %d klaar", ctx.cyclus.n, aantal_zakjes(ctx))


# Pauzeren en stoppen vanaf de HMI kan alleen als het zakje af is, dus hier.
#   stoppen  -> naar IDLE, ook als n < N   (guard wordt: [n = N of stop gevraagd])
#   pauzeren -> hier blijven tot "vulproces starten"
# Dit staat (nog) niet in het STM-diagram.

def do_order_bijwerken(ctx, t):
    c = ctx.cyclus
    if c.n >= aantal_zakjes(ctx) or c.stop_na_zakje:  # gereed [n = N]
        log.info("order klaar" if c.n >= aantal_zakjes(ctx) else "gestopt via de HMI na %d zakjes", c.n)
        return "IDLE"
    if c.pauze_gevraagd:
        if not ctx.cmd.start:
            return None
        c.pauze_gevraagd = False
        log.info("verder na pauze")
    c.i = 0  # gereed [n < N] / i := 0
    c.pogingen = 0
    return "NAAR_ONDERDEEL"


# =============================================================================
#  GESTOPT EN GEBLOKKEERD
# =============================================================================

def entry_gestopt(ctx) -> None:
    # onderbreek cyclus; verwerp recept. safe_off zet alle uitgangen uit en de rode lamp aan.
    ctx.devices.safe_off()
    ctx.recipe = None
    ctx.cyclus = CyclusData()
    if ctx.fault:
        log.error("gestopt door fout %s: %s", ctx.fault.code, ctx.fault.message)
    else:
        log.warning("gestopt (stop of noodstop)")


def do_gestopt(ctx, t):
    if not ctx.cmd.reset:
        return None
    if not veilig_en_oorzaak_weg(ctx):  # reset [veilig en oorzaak weg]
        log.warning("reset geweigerd: noodstop nog ingedrukt of oorzaak van de fout nog aanwezig")
        return None
    ctx.fault = None
    return "NAAR_HOME"
