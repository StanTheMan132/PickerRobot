"""Stappen die ELKE stappenmotor-test gebruikt: verbinden, aftellen, driver aan, vasthouden.

Je hoeft dit bestand normaal niet aan te passen: instellingen staan in instellingen.py.
De tests zelf staan in heen_terug.py en positie.py.
"""

from __future__ import annotations

import signal
import sys
import time

from . import instellingen as cfg
from .driver import RevPiPins, StepperDriver


# =============================================================================
#  VERBINDING EN MOTOR
# =============================================================================

def connect_to_revpi() -> RevPiPins:
    """Maak verbinding met de RevPi en controleer of alle ingestelde klemmen bestaan."""
    print("Verbinden met de RevPi ...")
    pins = RevPiPins()
    used = [cfg.STEP_UITGANG, cfg.DIR_UITGANG, cfg.ENABLE_UITGANG, cfg.ALARM_INGANG, cfg.STOP_INGANG]
    pins.check(*[name for name in used if name])
    print(f"    STEP={cfg.STEP_UITGANG}  DIR={cfg.DIR_UITGANG}  ENABLE={cfg.ENABLE_UITGANG or '-'}  "
          f"ALARM={cfg.ALARM_INGANG or '-'}  STOP={cfg.STOP_INGANG or '-'}")
    print(f"    Snelheid {cfg.SNELHEID} pulsen/s")
    check_pulse_reaches_terminal(pins)
    return pins


def check_pulse_reaches_terminal(pins: RevPiPins) -> None:
    """Controleer of een puls lang genoeg is om echt op de klem te komen.

    De RevPi stuurt zijn uitgangen eens per buscyclus naar de klemmen. Is een
    puls korter, dan kan hij tussen twee cycli in vallen en komt hij nooit bij
    de driver aan. We eisen een puls van minstens 1,5 x de buscyclus.
    """
    cycle = pins.bus_cycle_ms()
    if cycle is None:
        print("    Buscyclus van de RevPi onbekend; kan de pulslengte niet controleren.")
        return
    needed = 1.5 * cycle
    print(f"    Buscyclus RevPi: {cycle:g} ms, pulslengte: {cfg.PULS_LENGTE_MS:g} ms")
    if cfg.PULS_LENGTE_MS < needed:
        raise SystemExit(
            f"FOUT: PULS_LENGTE_MS ({cfg.PULS_LENGTE_MS:g}) is te kort voor de buscyclus van {cycle:g} ms: "
            f"de pulsen komen dan niet op de klem aan.\n"
            f"Zet in instellingen.py PULS_LENGTE_MS op minstens {needed:.0f} "
            f"en SNELHEID op maximaal {1000 / (2 * needed):.0f}."
        )


def make_motor(pins: RevPiPins) -> StepperDriver:
    """Maak de motor met alle waarden uit instellingen.py."""
    return StepperDriver(
        pins,
        step=cfg.STEP_UITGANG,
        direction=cfg.DIR_UITGANG,
        enable=cfg.ENABLE_UITGANG,
        enable_inverted=not cfg.DRIVER_AAN_ALS_ENABLE_AAN,
        alarm_input=cfg.ALARM_INGANG,
        alarm_level=cfg.ALARM_ALS_INGANG_AAN,
        left_is_dir_high=cfg.LINKS_IS_DIR_AAN,
        pulse_s=cfg.PULS_LENGTE_MS / 1000,
        dir_setup_s=cfg.RICHTING_WACHTTIJD_MS / 1000,
    )


# =============================================================================
#  AFTELLEN EN DRIVER AANZETTEN
# =============================================================================

def count_down() -> None:
    """Geef je 3 seconden om nog te annuleren met Ctrl+C."""
    print("\nDe motor gaat zo bewegen. Druk op Ctrl+C om te annuleren.")
    for second in (3, 2, 1):
        print(f"    {second} ...")
        time.sleep(1)


def switch_driver_on(motor: StepperDriver) -> bool:
    """Zet de driver aan. Geeft False terug als de driver meteen al alarm geeft."""
    print("\nDriver aanzetten ...")
    motor.enable(True)
    # De driver moet eerst opstarten; pulsen in die tijd zou hij negeren.
    print(f"    Wachten tot de driver klaar is ({cfg.DRIVER_OPSTART_WACHTTIJD:g} s) ...")
    time.sleep(cfg.DRIVER_OPSTART_WACHTTIJD)
    if motor.in_alarm():
        print(f"    FOUT: de driver geeft al alarm ({cfg.ALARM_INGANG}) voordat de motor beweegt.")
        print("    Controleer de bedrading, of zet ALARM_ALS_INGANG_AAN op False in instellingen.py.")
        return False
    print(f"    ENABLE-uitgang {cfg.ENABLE_UITGANG} staat nu "
          f"{'AAN' if cfg.DRIVER_AAN_ALS_ENABLE_AAN else 'UIT'} (= driver aan).")
    print("    Controle: de motoras moet nu VAST zitten (niet met de hand te draaien).")
    print("    Draait de as nog vrij? Dan werkt ENABLE andersom: zet DRIVER_AAN_ALS_ENABLE_AAN")
    print("    in instellingen.py op het tegenovergestelde, of haal de ENA-draad los.")
    return True


# =============================================================================
#  WACHTEN EN VASTHOUDEN
# =============================================================================

def wait_on_position(seconds: float) -> None:
    """Sta stil. De driver blijft aan, dus de motor houdt zijn positie vast."""
    print(f"\n    Wachten: {seconds:g} s stilstaan (driver blijft aan, positie wordt vastgehouden) ...")
    time.sleep(seconds)


def hold_position() -> None:
    """Houd de positie vast (driver blijft aan).

    - Gestart in een terminal: tot iemand op Enter drukt.
    - Gestart als PLC-programma (RevPi Commander, geen toetsenbord): tot het
      PLC-programma gestopt wordt. Daarna zet de test de driver uit.
    """
    print("\nMotor staat stil en houdt zijn positie vast (driver staat aan).")
    if sys.stdin is not None and sys.stdin.isatty():
        input("Druk op Enter om de driver uit te zetten ... ")
    else:
        print("Stop het PLC-programma in RevPi Commander om de driver uit te zetten.", flush=True)
        while True:
            time.sleep(1)


def stop_when_plc_stops() -> None:
    """Als RevPi Commander het programma stopt, behandel dat net als Ctrl+C.

    Zo wordt het uitzetten van de driver aan het eind altijd uitgevoerd.
    """
    def on_stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, on_stop)
