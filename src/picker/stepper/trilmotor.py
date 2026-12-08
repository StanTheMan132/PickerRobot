"""TEST 3: de trilmotor een paar keer aan en uit zetten.

Kies deze test met WELKE_TEST = "trilmotor" in instellingen.py.
Instellingen: TRIL_UITGANG, TRIL_AAN_TIJD, TRIL_UIT_TIJD, TRIL_HERHALINGEN,
TRIL_AAN_ALS_UITGANG_AAN.

Wat de test doet, van boven naar beneden (zie main() onderaan):
    1. Verbinding maken met de RevPi en de uitgang controleren.
    2. Aftellen van 3 naar 1, zodat je nog kunt annuleren.
    3. TRIL_HERHALINGEN keer: TRIL_AAN_TIJD s aan, dan TRIL_UIT_TIJD s uit.
    4. Trilmotor uit. Dit gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop.
"""

from __future__ import annotations

import time
from typing import Callable

from . import instellingen as cfg
from .driver import Pins, RevPiPins
from .opstart import count_down, stop_when_plc_stops


# =============================================================================
#  DE TRILMOTOR
# =============================================================================

class VibrationMotor:
    """Trilmotor op één digitale uitgang: aan of uit."""

    def __init__(self, pins: Pins, output: str, on_is_high: bool = True) -> None:
        self.pins = pins
        self.output = output
        self.on_is_high = on_is_high

    def set(self, on: bool) -> None:
        self.pins.write(self.output, on == self.on_is_high)
        self.pins.flush()

    def on(self) -> None:
        self.set(True)

    def off(self) -> None:
        self.set(False)


def run_cycles(
    motor: VibrationMotor,
    times: int,
    on_s: float,
    off_s: float,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """Zet de trilmotor ``times`` keer ``on_s`` seconden aan en ``off_s`` seconden uit."""
    for i in range(1, times + 1):
        say(f"\n>>> {i}/{times}: trilmotor AAN ({on_s:g} s)")
        motor.on()
        sleep(on_s)
        say(f"    {i}/{times}: trilmotor UIT ({off_s:g} s)")
        motor.off()
        if i < times:
            sleep(off_s)


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    if not cfg.TRIL_UITGANG:
        raise SystemExit("TRIL_UITGANG moet een klem zijn, bijv. \"O_2\".")
    times = cfg.TRIL_HERHALINGEN
    if not isinstance(times, int) or isinstance(times, bool) or times < 1:
        raise SystemExit(f"TRIL_HERHALINGEN moet een heel getal van minstens 1 zijn, niet {times!r}.")
    if cfg.TRIL_AAN_TIJD <= 0 or cfg.TRIL_UIT_TIJD < 0:
        raise SystemExit("TRIL_AAN_TIJD moet groter dan 0 zijn en TRIL_UIT_TIJD mag niet negatief zijn.")


# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 4 ACHTER ELKAAR
# =============================================================================

def main() -> None:
    print("=== TEST: TRILMOTOR AAN / UIT ===")
    check_settings()
    stop_when_plc_stops()

    # Stap 1: verbinding maken
    print("Verbinden met de RevPi ...")
    pins = RevPiPins()
    pins.check(cfg.TRIL_UITGANG)
    print(f"    TRILMOTOR={cfg.TRIL_UITGANG}  {cfg.TRIL_HERHALINGEN} x "
          f"{cfg.TRIL_AAN_TIJD:g} s aan / {cfg.TRIL_UIT_TIJD:g} s uit")
    motor = VibrationMotor(pins, cfg.TRIL_UITGANG, on_is_high=cfg.TRIL_AAN_ALS_UITGANG_AAN)
    motor.off()

    try:
        # Stap 2: aftellen
        count_down()

        # Stap 3: aan / uit
        run_cycles(motor, cfg.TRIL_HERHALINGEN, cfg.TRIL_AAN_TIJD, cfg.TRIL_UIT_TIJD)
        print("\nTEST KLAAR")
        print("Trilde de motor niet? Controleer de bedrading en het lampje van "
              f"{cfg.TRIL_UITGANG} op de DIO, of zet TRIL_AAN_ALS_UITGANG_AAN op False.")
    except KeyboardInterrupt:
        print("\nGestopt (Ctrl+C of PLC-programma gestopt).")
    finally:
        # Stap 4: altijd netjes afsluiten
        print("Trilmotor uitzetten en verbinding sluiten.")
        motor.off()
        pins.close()
