"""X/Y-portaal. De stepper-drivers doen de beweging; wij geven opdrachten en kijken of het klaar is."""

from __future__ import annotations

from .. import instellingen as ins


def naar_home(ctx) -> None:
    """Start het homen van alle assen (naar de eindschakelaar)."""
    ctx.devices.gantry.home(ins.HOME_SNELHEID)


def home_bereikt(ctx) -> bool:
    return ctx.devices.gantry.is_homed()


def naar_positie(ctx, positie: tuple[float, float]) -> None:
    """Start een beweging naar (x, y) in mm. Kijk met positie_bereikt() of hij er is."""
    x, y = positie
    ctx.devices.gantry.move_to(x, y)


def positie_bereikt(ctx) -> bool:
    # TODO: de "klaar"-signalen kunnen vlak na de opdracht nog van de vorige beweging zijn.
    #       Wachten tot ze eerst laag worden (of een korte minimumtijd), als de driver gekozen is.
    return ctx.devices.gantry.is_done()


# --- Handmatig verplaatsen ----------------------------------------------------

def as_van(ctx, naam: str):
    """De stappenmotor "x" of "y", of None als die (nog) niet is aangesloten."""
    return getattr(ctx.devices.gantry, naam)


def verplaats(ctx, naam: str, richting: int, procent: float) -> None:
    """Laat as ``naam`` bewegen zolang deze functie elke cyclus wordt aangeroepen.

    richting +1 = heen (van home af), -1 = terug (naar home, stopt bij de eindschakelaar),
    0 = stil. procent = snelheid in % van JOG_SNELHEID.
    """
    motor = as_van(ctx, naam)
    if motor is None:
        return  # niet aangesloten
    if richting:
        motor.driver(True)
    motor.jog(richting, ins.JOG_SNELHEID * procent / 100)


def stop_alle(ctx) -> None:
    for motor in ctx.devices.gantry.axes():
        motor.stop()
