"""Test: stappenmotor heen draaien, wachten, terug draaien, positie vasthouden.

Starten (op de RevPi):

    python3 -m picker.stepper          in een terminal (vanuit de map src)
    start_stepper.py                   als startprogramma in RevPi Commander

Alles wat je kunt instellen (rondjes, richting, wachttijd, snelheid,
aansluitingen) staat in instellingen.py.

Wat het script doet, van boven naar beneden (zie main() onderaan):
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

import signal
import sys
import time

from . import instellingen as cfg
from .driver import DriverAlarm, RevPiPins, StepperDriver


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
#  STAP 1: VERBINDING EN MOTOR
# =============================================================================

def connect_to_revpi() -> RevPiPins:
    """Maak verbinding met de RevPi en controleer of alle ingestelde klemmen bestaan."""
    print("Verbinden met de RevPi ...")
    pins = RevPiPins()
    used = [cfg.STEP_UITGANG, cfg.DIR_UITGANG, cfg.ENABLE_UITGANG, cfg.ALARM_INGANG, cfg.STOP_INGANG]
    pins.check(*[name for name in used if name])
    print(f"    STEP={cfg.STEP_UITGANG}  DIR={cfg.DIR_UITGANG}  ENABLE={cfg.ENABLE_UITGANG or '-'}  "
          f"ALARM={cfg.ALARM_INGANG or '-'}  STOP={cfg.STOP_INGANG or '-'}")
    print(f"    {cfg.PULSEN_PER_RONDJE} pulsen = 1 rondje, snelheid {cfg.SNELHEID} pulsen/s")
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
#  STAP 2 EN 3: AFTELLEN EN DRIVER AANZETTEN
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
#  STAP 4 T/M 7: BEWEGEN, WACHTEN, VASTHOUDEN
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


def wait_on_position(seconds: float) -> None:
    """Sta stil. De driver blijft aan, dus de motor houdt zijn positie vast."""
    print(f"\n    Wachten: {seconds:g} s stilstaan (driver blijft aan, positie wordt vastgehouden) ...")
    time.sleep(seconds)


def hold_position() -> None:
    """Houd de positie vast (driver blijft aan).

    - Gestart in een terminal: tot iemand op Enter drukt.
    - Gestart als PLC-programma (RevPi Commander, geen toetsenbord): tot het
      PLC-programma gestopt wordt. Dan zet stap 8 de driver uit.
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

    Zo wordt stap 8 (driver uitzetten) altijd uitgevoerd.
    """
    def on_stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, on_stop)


# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 8 ACHTER ELKAAR
# =============================================================================

def main() -> None:
    check_settings()
    stop_when_plc_stops()
    heen = heen_pulses()     # uit HEEN_PULSEN, of anders HEEN_RONDJES
    terug = terug_pulses()   # uit TERUG_PULSEN, of anders TERUG_RONDJES
    terug_side = other_side(cfg.HEEN_RICHTING)

    # Stap 1: verbinding maken en de motor klaarzetten
    pins = connect_to_revpi()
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


if __name__ == "__main__":
    main()
