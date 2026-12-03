"""TEST 1: heen draaien, wachten, terug draaien, positie vasthouden.

Kies deze test met WELKE_TEST = "heen-en-terug" in instellingen.py.
Instellingen: HEEN_RICHTING, HEEN_RONDJES / HEEN_PULSEN, WACHTTIJD,
TERUG_RONDJES / TERUG_PULSEN.

Wat de test doet, van boven naar beneden (zie main() onderaan):
    1. Verbinding maken met de RevPi en de aansluitingen controleren.
    2. Aftellen van 3 naar 1, zodat je nog kunt annuleren.
    3. Driver aanzetten en controleren dat hij geen alarm geeft.
    4. HEEN draaien.
    5. WACHTTIJD seconden stilstaan (driver blijft aan, motor houdt positie).
    6. TERUG draaien, de andere kant op.
    7. Positie vasthouden tot je op Enter drukt (of tot het PLC-programma stopt).
    8. Driver uitzetten. Dit gebeurt ook altijd bij een fout of Ctrl+C.
"""

from __future__ import annotations

import time

from . import instellingen as cfg
from .driver import DriverAlarm, StepperDriver
from .opstart import (
    connect_to_revpi,
    count_down,
    hold_position,
    make_motor,
    stop_when_plc_stops,
    switch_driver_on,
    wait_on_position,
)


# =============================================================================
#  REKENEN EN TEKST
# =============================================================================

def rounds_to_pulses(rounds: float) -> int:
    """Reken rondjes om naar pulsen. Bijv. 2 rondjes x 400 = 800 pulsen."""
    return round(rounds * cfg.PULSEN_PER_RONDJE)


def heen_pulses() -> int:
    """Pulsen heen: HEEN_PULSEN als die is ingevuld, anders HEEN_RONDJES omgerekend."""
    if cfg.HEEN_PULSEN is not None:
        return cfg.HEEN_PULSEN
    return rounds_to_pulses(cfg.HEEN_RONDJES)


def terug_pulses() -> int:
    """Pulsen terug: TERUG_PULSEN als die is ingevuld, anders TERUG_RONDJES omgerekend."""
    if cfg.TERUG_PULSEN is not None:
        return cfg.TERUG_PULSEN
    return rounds_to_pulses(cfg.TERUG_RONDJES)


def as_text(pulses: int) -> str:
    """Bijv. '800 pulsen (2.00 rondjes)' voor in de meldingen."""
    return f"{pulses} pulsen ({pulses / cfg.PULSEN_PER_RONDJE:.2f} rondjes)"


def other_side(side: str) -> str:
    """'links' wordt 'rechts' en andersom."""
    return "rechts" if side == "links" else "links"


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    if cfg.HEEN_RICHTING not in ("links", "rechts"):
        raise SystemExit(f'HEEN_RICHTING moet "links" of "rechts" zijn, niet {cfg.HEEN_RICHTING!r}.')
    for name in ("HEEN_PULSEN", "TERUG_PULSEN"):
        value = getattr(cfg, name)
        if value is not None and (not isinstance(value, int) or isinstance(value, bool)):
            raise SystemExit(f"{name} moet None of een heel getal zijn (bijv. 37), niet {value!r}.")
    if heen_pulses() <= 0:
        raise SystemExit("Heen moet minstens 1 puls zijn (HEEN_RONDJES of HEEN_PULSEN te klein).")
    if terug_pulses() < 0 or cfg.WACHTTIJD < 0:
        raise SystemExit("Terug (rondjes/pulsen) en WACHTTIJD mogen niet negatief zijn.")


# =============================================================================
#  BEWEGEN
# =============================================================================

def move_one_way(motor: StepperDriver, label: str, side: str, pulses: int) -> bool:
    """Draai naar 'links' of 'rechts'. Geeft True terug als alle pulsen gegeven zijn."""
    print(f"\n>>> {label}: naar {side.upper()}, {as_text(pulses)}, "
          f"duurt ongeveer {pulses / cfg.SNELHEID:.1f} s")

    start = time.monotonic()
    if side == "links":
        done = motor.move_left(pulses, cfg.SNELHEID, stop_input=cfg.STOP_INGANG)
    else:
        done = motor.move_right(pulses, cfg.SNELHEID, stop_input=cfg.STOP_INGANG)
    seconds = time.monotonic() - start

    if done == pulses:
        print(f"    Op positie: {as_text(done)} in {seconds:.1f} s.")
        return True
    print(f"    GESTOPT na {as_text(done)}: eindschakelaar {cfg.STOP_INGANG} werd geraakt.")
    return False


# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 8 ACHTER ELKAAR
# =============================================================================

def main() -> None:
    print("=== TEST: HEEN EN TERUG ===")
    check_settings()
    stop_when_plc_stops()
    heen = heen_pulses()     # uit HEEN_PULSEN, of anders HEEN_RONDJES
    terug = terug_pulses()   # uit TERUG_PULSEN, of anders TERUG_RONDJES
    terug_side = other_side(cfg.HEEN_RICHTING)

    # Stap 1: verbinding maken en de motor klaarzetten
    pins = connect_to_revpi()
    print(f"    {cfg.PULSEN_PER_RONDJE} pulsen = 1 rondje")
    motor = make_motor(pins)

    try:
        # Stap 2: aftellen
        count_down()

        # Stap 3: driver aan
        if not switch_driver_on(motor):
            return

        # Stap 4: heen
        if not move_one_way(motor, "HEEN", cfg.HEEN_RICHTING, heen):
            print("\nTEST NIET VOLLEDIG (zie hierboven)")
            return

        # Stap 5 en 6: wachten en terug (alleen als terug groter is dan 0)
        if terug > 0:
            wait_on_position(cfg.WACHTTIJD)
            if not move_one_way(motor, "TERUG", terug_side, terug):
                print("\nTEST NIET VOLLEDIG (zie hierboven)")
                return

        print("\nTEST GESLAAGD")

        # Stap 7: positie vasthouden (tot Enter, of tot het PLC-programma stopt)
        hold_position()

    except DriverAlarm as alarm:
        print(f"\n    DRIVER-ALARM na {abs(alarm.steps_done)} pulsen: "
              "de motor kon niet volgen of de driver geeft een fout.")
        print("TEST MISLUKT")
    except KeyboardInterrupt:
        print("\nGestopt (Ctrl+C of PLC-programma gestopt).")
    finally:
        # Stap 8: altijd netjes afsluiten
        print("Driver uitzetten en verbinding sluiten.")
        motor.off()
        pins.close()
