"""TEST 2: van de startpositie langs een rij posities (in mm) en weer terug naar de start.

Kies deze test met WELKE_TEST = "positie" in instellingen.py.
Instellingen: PULSEN_PER_MM, POSITIES, WACHTTIJD_OP_POSITIE.

Posities
--------
- De plek waar de motor staat als de test begint, is de STARTPOSITIE = 0 mm.
- Elke positie is gemeten VANAF DE STARTPOSITIE, niet vanaf de vorige positie.
  Positief = links van de start, negatief = rechts van de start.
  ("B", 800)  -> 800 mm links van de start
  ("D", -50)  -> 50 mm rechts van de start
- Het script rekent zelf uit hoe ver en welke kant op het is vanaf waar de
  motor NU staat. Van A (500) naar B (800) = 300 mm naar links.
- Het script onthoudt waar de motor is door de gegeven pulsen te tellen.
  (De RevPi kan de encoder van de CL57Y niet uitlezen; als er pulsen verloren
  gaan, weet het script dat niet. Controleer daarom met het oog of de motor
  echt weer op zijn startpunt uitkomt.)

Wat de test doet, van boven naar beneden (zie main() onderaan):
    1. Verbinding maken met de RevPi en de aansluitingen controleren.
    2. Aftellen van 3 naar 1, zodat je nog kunt annuleren.
    3. Driver aanzetten en controleren dat hij geen alarm geeft.
    4. Startpositie onthouden: hier is 0 mm.
    5. Voor elke positie in POSITIES: erheen, dan WACHTTIJD_OP_POSITIE seconden
       stilstaan (driver blijft aan, motor houdt positie).
    6. Terug naar de startpositie (0 mm).
    7. Positie vasthouden tot je op Enter drukt (of tot het PLC-programma stopt).
    8. Driver uitzetten. Dit gebeurt ook altijd bij een fout of Ctrl+C.
"""

from __future__ import annotations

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
#  POSITIE BIJHOUDEN
# =============================================================================

class Position:
    """Onthoudt waar de motor is, geteld in pulsen vanaf de startpositie.

    pulses = 0     -> op de startpositie
    pulses > 0     -> links van de start
    pulses < 0     -> rechts van de start
    """

    def __init__(self, motor: StepperDriver) -> None:
        self.motor = motor
        self.pulses = 0  # bij het begin staan we op de startpositie

    def mm(self) -> float:
        """Huidige positie in millimeters."""
        return self.pulses / cfg.PULSEN_PER_MM

    def go_to(self, target_mm: float, name: str) -> bool:
        """Beweeg naar ``target_mm``. Geeft True terug als de positie bereikt is.

        Het script rekent uit hoe ver het nog is vanaf waar de motor NU staat,
        en welke kant op dat is.
        """
        target = round(target_mm * cfg.PULSEN_PER_MM)  # doel in pulsen
        distance = target - self.pulses  # nog te gaan: + = naar links, - = naar rechts
        side = "links" if distance > 0 else "rechts"

        print(f"\n>>> Naar {name} ({target_mm:g} mm)")
        print(f"    Nu op {self.mm():.1f} mm. Nog {abs(distance)} pulsen "
              f"({abs(distance) / cfg.PULSEN_PER_MM:.1f} mm) naar {side.upper()}, "
              f"duurt ongeveer {abs(distance) / cfg.SNELHEID:.1f} s")
        if distance == 0:
            print("    Staat er al.")
            return True

        try:
            if distance > 0:
                done = self.motor.move_left(distance, cfg.SNELHEID, stop_input=cfg.STOP_INGANG)
                self.pulses += done
            else:
                done = self.motor.move_right(-distance, cfg.SNELHEID, stop_input=cfg.STOP_INGANG)
                self.pulses -= done
        except DriverAlarm as alarm:
            # Ook bij een alarm bijhouden hoeveel pulsen er al gegeven waren.
            self.pulses += abs(alarm.steps_done) if distance > 0 else -abs(alarm.steps_done)
            print(f"    Positie bij het alarm: {self.mm():.1f} mm")
            raise

        if self.pulses == target:
            print(f"    Op {name}: {self.mm():.1f} mm.")
            return True
        print(f"    GESTOPT op {self.mm():.1f} mm in plaats van {target_mm:g} mm: "
              f"eindschakelaar {cfg.STOP_INGANG} werd geraakt.")
        return False


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    if cfg.PULSEN_PER_MM <= 0:
        raise SystemExit("PULSEN_PER_MM moet groter zijn dan 0.")
    if cfg.WACHTTIJD_OP_POSITIE < 0:
        raise SystemExit("WACHTTIJD_OP_POSITIE mag niet negatief zijn.")
    if not cfg.POSITIES:
        raise SystemExit("POSITIES is leeg: zet er minstens één positie in, bijv. (\"A\", 100),")
    for entry in cfg.POSITIES:
        if not (isinstance(entry, tuple) and len(entry) == 2 and isinstance(entry[1], (int, float))):
            raise SystemExit(f'Elke positie moet er zo uitzien: ("naam", millimeters), niet {entry!r}.')


def show_route() -> None:
    """Laat vooraf zien welke posities de motor gaat afrijden."""
    print(f"    {cfg.PULSEN_PER_MM:g} pulsen = 1 mm. Route:")
    print("        start = 0 mm")
    for name, mm in cfg.POSITIES:
        side = "links" if mm > 0 else "rechts" if mm < 0 else "op de start"
        print(f"        {name} = {mm:g} mm ({side})")
    print("        start = 0 mm")


# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 8 ACHTER ELKAAR
# =============================================================================

def main() -> None:
    print("=== TEST: LANGS POSITIES EN TERUG NAAR START ===")
    check_settings()
    stop_when_plc_stops()

    # Stap 1: verbinding maken en de motor klaarzetten
    pins = connect_to_revpi()
    show_route()
    motor = make_motor(pins)

    try:
        # Stap 2: aftellen
        count_down()

        # Stap 3: driver aan
        if not switch_driver_on(motor):
            return

        # Stap 4: startpositie onthouden
        position = Position(motor)
        print("\n    Startpositie onthouden: hier is 0 mm.")

        # Stap 5: alle posities aflopen, op elke positie even wachten
        for name, mm in cfg.POSITIES:
            if not position.go_to(mm, f"positie {name}"):
                print("\nTEST NIET VOLLEDIG (zie hierboven)")
                return
            wait_on_position(cfg.WACHTTIJD_OP_POSITIE)

        # Stap 6: terug naar de startpositie
        if not position.go_to(0, "startpositie"):
            print("\nTEST NIET VOLLEDIG (zie hierboven)")
            return

        print("\nTEST GESLAAGD: volgens de getelde pulsen staat de motor weer op 0 mm.")
        print("Controleer met het oog of hij echt op zijn startpunt staat.")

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
