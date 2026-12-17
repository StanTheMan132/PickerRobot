"""VUL-TEST: lucht geven tot de druk STOP_BIJ_BAR haalt, dan alles uit.

Kies deze test met WELKE_TEST = "vullen" in picker/kleppen/instellingen.py.
Starten: start_kleppen.py (RevPi Commander) of  python3 -m picker.kleppen  (terminal, in de map src).
Instellingen: VUL_KLEP_HEEN, VUL_KLEP_TERUG, EERST_ONTLUCHTEN, ONTLUCHT_TIJD, STOP_BIJ_BAR, MAX_VUL_TIJD, START_MAX_BAR,
VUL_MEET_INTERVAL, NA_METEN, en de drukmeter-instellingen van de test "druk".

De klep is dubbel aangestuurd: VUL_KLEP_HEEN (O_5) stuurt hem naar "heen",
VUL_KLEP_TERUG (O_7) naar "terug". Er staat nooit heen EN terug tegelijk aan.

Wat de test doet, van boven naar beneden (zie main() onderaan):
    1. Verbinden, heen en terug uit. Als EERST_ONTLUCHTEN: klep ONTLUCHT_TIJD s naar
       "terug", zodat de lucht aan de heen-kant wegloopt. Druk meten: hoort ~0 bar te zijn.
       De MAIN klep staat altijd aan en wordt door deze test niet aangeraakt.
    2. Aftellen van 3 naar 1, zodat je nog kunt annuleren.
    3. De klep naar "heen": de druk loopt op.
       Elke VUL_MEET_INTERVAL s de druk lezen.
         - druk >= STOP_BIJ_BAR  -> ALLES UIT (klaar)
         - langer dan MAX_VUL_TIJD -> ALLES UIT en een foutmelding (lek? klep dicht?)
    4. Nog NA_METEN s de druk printen: zakt hij weer, of blijft hij staan?
    5. Alles uit. Dit gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop.
"""

from __future__ import annotations

import time
from typing import Callable, Protocol

from picker.stepper.driver import RevPiPins
from picker.stepper.opstart import count_down, stop_when_plc_stops

from . import instellingen as cfg
from .druk import check_settings as check_meter_settings
from .druk import mv_to_bar


class FillPins(Protocol):
    """Wat deze test van de I/O nodig heeft. In de tests vervangen door nep-I/O."""

    def read_value(self, name: str) -> int: ...
    def write(self, name: str, value: bool) -> None: ...
    def flush(self) -> None: ...


# =============================================================================
#  UITGANGEN EN DRUK
# =============================================================================

def all_outputs() -> list[str]:
    """De uitgangen die deze test schakelt. De MAIN klep hoort er niet bij: die staat altijd aan."""
    return [cfg.VUL_KLEP_HEEN, cfg.VUL_KLEP_TERUG]


def all_off(pins: FillPins) -> None:
    """Heen en terug uit, in één keer naar de klemmen."""
    for output in all_outputs():
        pins.write(output, False)
    pins.flush()


def start_filling(pins: FillPins) -> None:
    """Klep naar heen. Terug eerst uit: nooit heen en terug tegelijk."""
    pins.write(cfg.VUL_KLEP_TERUG, False)
    pins.write(cfg.VUL_KLEP_HEEN, True)
    pins.flush()


def vent(
    pins: FillPins,
    seconds: float,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Klep ``seconds`` s naar terug (heen uit): de druk aan de heen-kant loopt weg. Daarna beide uit."""
    pins.write(cfg.VUL_KLEP_HEEN, False)
    pins.write(cfg.VUL_KLEP_TERUG, True)
    pins.flush()
    try:
        sleep(seconds)
    finally:
        all_off(pins)


def read_bar(pins: FillPins) -> float:
    return mv_to_bar(pins.read_value(cfg.MEET_INGANG))


# =============================================================================
#  DE TEST
# =============================================================================

def fill_until(
    pins: FillPins,
    stop_bar: float,
    max_s: float,
    interval_s: float,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    say: Callable[[str], None] = print,
) -> tuple[bool, float, float]:
    """Lucht geven tot ``stop_bar``, dan alles uit.

    Geeft (gehaald, druk in bar, tijd in s) terug. gehaald = False als ``max_s`` verstreek.
    """
    start = clock()
    last_print = None
    start_filling(pins)
    try:
        while True:
            bar = read_bar(pins)
            elapsed = clock() - start
            if bar >= stop_bar:
                all_off(pins)
                return True, bar, elapsed
            if elapsed >= max_s:
                all_off(pins)
                return False, bar, elapsed
            if last_print is None or elapsed - last_print >= 0.5:  # niet elke meting printen
                say(f"{elapsed:6.2f} s   {bar:5.2f} bar")
                last_print = elapsed
            sleep(interval_s)
    finally:
        all_off(pins)  # ook bij Ctrl+C / PLC-stop / fout midden in het vullen


def measure_after(
    pins: FillPins,
    seconds: float,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """Na het uitzetten nog ``seconds`` s elke seconde de druk printen."""
    for s in range(int(seconds)):
        sleep(1)
        say(f"  na {s + 1:3d} s   {read_bar(pins):5.2f} bar")


# =============================================================================
#  INSTELLINGEN CONTROLEREN
# =============================================================================

def _is_output(value) -> bool:
    return isinstance(value, str) and value.startswith("O_") and value[2:].isdigit()


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    check_meter_settings()
    for name in ("VUL_KLEP_HEEN", "VUL_KLEP_TERUG"):
        if not _is_output(getattr(cfg, name)):
            raise SystemExit(f'{name} moet een klem zijn zoals "O_5", niet {getattr(cfg, name)!r}.')
    if cfg.VUL_KLEP_HEEN == cfg.VUL_KLEP_TERUG:
        raise SystemExit("VUL_KLEP_HEEN en VUL_KLEP_TERUG moeten verschillende klemmen zijn.")
    if not 0 < cfg.STOP_BIJ_BAR <= cfg.MAX_DRUK_BAR:
        raise SystemExit(f"STOP_BIJ_BAR moet tussen 0 en {cfg.MAX_DRUK_BAR:g} bar liggen, niet {cfg.STOP_BIJ_BAR!r}.")
    if not 0 <= cfg.START_MAX_BAR < cfg.STOP_BIJ_BAR:
        raise SystemExit("START_MAX_BAR moet tussen 0 en STOP_BIJ_BAR liggen.")
    if cfg.EERST_ONTLUCHTEN and cfg.ONTLUCHT_TIJD <= 0:
        raise SystemExit("ONTLUCHT_TIJD moet groter dan 0 zijn.")
    if cfg.MAX_VUL_TIJD <= 0 or cfg.VUL_MEET_INTERVAL <= 0 or cfg.NA_METEN < 0:
        raise SystemExit("MAX_VUL_TIJD en VUL_MEET_INTERVAL moeten groter dan 0 zijn, NA_METEN niet negatief.")


# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 5 ACHTER ELKAAR
# =============================================================================

def main() -> None:
    print(f"=== TEST: VULLEN TOT {cfg.STOP_BIJ_BAR:g} BAR ===")
    check_settings()
    stop_when_plc_stops()

    # Stap 1: verbinden, alles uit, begindruk
    pins = RevPiPins()
    pins.check(cfg.MEET_INGANG, *all_outputs())
    all_off(pins)
    print(f"    HEEN={cfg.VUL_KLEP_HEEN}  TERUG={cfg.VUL_KLEP_TERUG}  "
          f"drukmeter={cfg.MEET_INGANG}")
    try:
        if cfg.EERST_ONTLUCHTEN:
            print(f"    Druk voor ontluchten: {read_bar(pins):.2f} bar")
            print(f"    Ontluchten: klep {cfg.ONTLUCHT_TIJD:g} s naar terug ({cfg.VUL_KLEP_TERUG}) ...")
            vent(pins, cfg.ONTLUCHT_TIJD)
        bar = read_bar(pins)
        print(f"    Begindruk: {bar:.2f} bar")
        if bar > cfg.START_MAX_BAR:
            raise SystemExit(
                f"FOUT: de druk is al {bar:.2f} bar voor het vullen (verwacht onder {cfg.START_MAX_BAR:g} bar).\n"
                "Zakte de druk niet bij het ontluchten? Dan zit de drukmeter waarschijnlijk aan de kant\n"
                "die bij terug onder druk komt, of de drukmeter wijkt af (MEET_INGANG / omrekening)."
            )

        # Stap 2: aftellen
        count_down()

        # Stap 3: vullen
        print(f"\nVullen: klep naar heen. Stopt bij {cfg.STOP_BIJ_BAR:g} bar "
              f"of na {cfg.MAX_VUL_TIJD:g} s.")
        reached, bar, elapsed = fill_until(pins, cfg.STOP_BIJ_BAR, cfg.MAX_VUL_TIJD, cfg.VUL_MEET_INTERVAL)
        if reached:
            print(f">>> {bar:.2f} bar gehaald na {elapsed:.2f} s: ALLES UIT")
        else:
            print(f">>> FOUT: na {elapsed:.1f} s pas {bar:.2f} bar, {cfg.STOP_BIJ_BAR:g} bar niet gehaald: ALLES UIT.")
            print("    Lek? Staat de MAIN klep / lucht aan? Zit de drukmeter achter de goede kant van de klep?")

        # Stap 4: nameten
        if cfg.NA_METEN:
            print(f"\nNog {cfg.NA_METEN:g} s meten met alles uit:")
            measure_after(pins, cfg.NA_METEN)
        print("\nTEST KLAAR")
    except KeyboardInterrupt:
        print("\nGestopt (Ctrl+C of PLC-programma gestopt).")
    finally:
        # Stap 5: altijd alles uit
        print("Heen en terug uit, verbinding sluiten.")
        all_off(pins)
        pins.close()
