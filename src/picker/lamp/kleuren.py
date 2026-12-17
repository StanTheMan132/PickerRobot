"""LAMP-TEST: de signaallamp met rood, geel en groen.

Starten: start_lamp.py (RevPi Commander) of  python3 -m picker.lamp  (terminal, in de map src).
Instellingen (in picker/lamp/instellingen.py): WELKE_TEST, ROOD, GEEL, GROEN, HERHALINGEN,
KLEUREN, AAN_TIJD, UIT_TIJD (test "na-elkaar"), KNIPPER_KEER, KNIPPER_AAN, KNIPPER_UIT
(test "knipperen") en ALLES_AAN_TIJD (test "alles-aan").

Wat de test doet, van boven naar beneden (zie main() onderaan):
    1. Verbinding maken met de RevPi en de klemmen controleren. Alle kleuren uit.
    2. Aftellen van 3 naar 1, zodat je nog kunt annuleren.
    3. De gekozen test.
    4. Alle kleuren uit. Dit gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop.
"""

from __future__ import annotations

import time
from typing import Callable

from picker.stepper.driver import Pins, RevPiPins
from picker.stepper.opstart import stop_when_plc_stops

from . import instellingen as cfg

TESTS = ("na-elkaar", "knipperen", "alles-aan")
COLOURS = ("rood", "geel", "groen")


# =============================================================================
#  DE LAMP
# =============================================================================

class Lamp:
    """Signaallamp met een uitgang per kleur."""

    def __init__(self, pins: Pins, outputs: dict[str, str]) -> None:
        self.pins = pins
        self.outputs = outputs  # kleur -> klem, bijv. {"rood": "O_10"}

    def show(self, *colours: str) -> None:
        """Zet precies deze kleuren aan en de rest uit."""
        for colour, output in self.outputs.items():
            self.pins.write(output, colour in colours)
        self.pins.flush()

    def off(self) -> None:
        self.show()


def outputs_from_settings() -> dict[str, str]:
    return {"rood": cfg.ROOD, "geel": cfg.GEEL, "groen": cfg.GROEN}


# =============================================================================
#  DE TESTS
# =============================================================================

def run_one_by_one(
    lamp: Lamp,
    colours: list[str],
    on_s: float,
    off_s: float,
    repeats: int = 1,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """TEST "na-elkaar": elke kleur ``on_s`` s aan, dan ``off_s`` s alles uit."""
    steps = [(r, c) for r in range(1, repeats + 1) for c in colours]
    for i, (r, colour) in enumerate(steps, start=1):
        rep = f" (ronde {r}/{repeats})" if repeats > 1 else ""
        say(f">>> {i}/{len(steps)}{rep}: {colour.upper()} aan ({lamp.outputs[colour]})")
        lamp.show(colour)
        sleep(on_s)
        lamp.off()
        if i < len(steps):
            sleep(off_s)


def run_blink(
    lamp: Lamp,
    colours: list[str],
    times: int,
    on_s: float,
    off_s: float,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """TEST "knipperen": de kleuren ``times`` keer tegelijk aan en uit."""
    say(f">>> {' + '.join(c.upper() for c in colours)} knipperen, {times} keer")
    for i in range(times):
        lamp.show(*colours)
        sleep(on_s)
        lamp.off()
        if i < times - 1:
            sleep(off_s)


def run_all_on(
    lamp: Lamp,
    on_s: float,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """TEST "alles-aan": rood, geel en groen tegelijk aan."""
    say(f">>> ROOD + GEEL + GROEN aan voor {on_s:g} s")
    lamp.show(*lamp.outputs)
    sleep(on_s)
    lamp.off()


# =============================================================================
#  INSTELLINGEN CONTROLEREN
# =============================================================================

def _is_output(value) -> bool:
    return isinstance(value, str) and value.startswith("O_") and value[2:].isdigit()


def _is_number(value, minimum: float = 0) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value >= minimum


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    if cfg.WELKE_TEST not in TESTS:
        raise SystemExit(f"WELKE_TEST moet een van {', '.join(TESTS)} zijn, niet {cfg.WELKE_TEST!r}.")
    outputs = outputs_from_settings()
    for colour, output in outputs.items():
        if not _is_output(output):
            raise SystemExit(f'{colour.upper()} moet een klem zijn zoals "O_8", niet {output!r}.')
    if len(set(outputs.values())) != len(outputs):
        raise SystemExit(f"ROOD, GEEL en GROEN moeten op verschillende klemmen zitten: {outputs}.")
    if not isinstance(cfg.HERHALINGEN, int) or isinstance(cfg.HERHALINGEN, bool) or cfg.HERHALINGEN < 1:
        raise SystemExit(f"HERHALINGEN moet een heel getal van minstens 1 zijn, niet {cfg.HERHALINGEN!r}.")
    if cfg.WELKE_TEST in ("na-elkaar", "knipperen"):
        if not cfg.KLEUREN or any(c not in COLOURS for c in cfg.KLEUREN):
            raise SystemExit(f'KLEUREN moet een lijst zijn met "rood", "geel" en/of "groen", niet {cfg.KLEUREN!r}.')
    if cfg.WELKE_TEST == "na-elkaar" and not (_is_number(cfg.AAN_TIJD, 0.01) and _is_number(cfg.UIT_TIJD)):
        raise SystemExit("AAN_TIJD moet groter dan 0 zijn en UIT_TIJD mag niet negatief zijn.")
    if cfg.WELKE_TEST == "knipperen":
        if not isinstance(cfg.KNIPPER_KEER, int) or cfg.KNIPPER_KEER < 1:
            raise SystemExit(f"KNIPPER_KEER moet een heel getal van minstens 1 zijn, niet {cfg.KNIPPER_KEER!r}.")
        if not (_is_number(cfg.KNIPPER_AAN, 0.01) and _is_number(cfg.KNIPPER_UIT, 0.01)):
            raise SystemExit("KNIPPER_AAN en KNIPPER_UIT moeten groter dan 0 zijn.")
    if cfg.WELKE_TEST == "alles-aan" and not _is_number(cfg.ALLES_AAN_TIJD, 0.01):
        raise SystemExit("ALLES_AAN_TIJD moet groter dan 0 zijn.")


# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 4 ACHTER ELKAAR
# =============================================================================

def count_down() -> None:
    """Geef je 3 seconden om nog te annuleren met Ctrl+C."""
    print("\nDe lamp gaat zo aan. Druk op Ctrl+C om te annuleren.")
    for second in (3, 2, 1):
        print(f"    {second} ...")
        time.sleep(1)


def run_chosen_test(lamp: Lamp) -> None:
    if cfg.WELKE_TEST == "na-elkaar":
        run_one_by_one(lamp, list(cfg.KLEUREN), cfg.AAN_TIJD, cfg.UIT_TIJD, cfg.HERHALINGEN)
    elif cfg.WELKE_TEST == "knipperen":
        for r in range(cfg.HERHALINGEN):
            if r:
                time.sleep(cfg.KNIPPER_UIT)
            run_blink(lamp, list(cfg.KLEUREN), cfg.KNIPPER_KEER, cfg.KNIPPER_AAN, cfg.KNIPPER_UIT)
    else:
        run_all_on(lamp, cfg.ALLES_AAN_TIJD)


def main() -> None:
    print(f"=== TEST: LAMP ROOD / GEEL / GROEN ({cfg.WELKE_TEST}) ===")
    check_settings()
    stop_when_plc_stops()

    # Stap 1: verbinding maken, alles uit
    print("Verbinden met de RevPi ...")
    outputs = outputs_from_settings()
    pins = RevPiPins()
    pins.check(*outputs.values())
    lamp = Lamp(pins, outputs)
    lamp.off()
    print(f"    ROOD={cfg.ROOD}  GEEL={cfg.GEEL}  GROEN={cfg.GROEN}")

    try:
        # Stap 2: aftellen
        count_down()

        # Stap 3: de test
        run_chosen_test(lamp)
        print("\nTEST KLAAR")
        print("Brandde er een verkeerde kleur? Wissel dan ROOD/GEEL/GROEN in instellingen.py of de draden.")
        print("Brandde er niets? Kijk of het lampje van de uitgang op de DIO aangaat en controleer")
        print("de voeding van de lamp (24 V) en de 0 V / gemeenschappelijke draad.")
    except KeyboardInterrupt:
        print("\nGestopt (Ctrl+C of PLC-programma gestopt).")
    finally:
        # Stap 4: altijd netjes afsluiten
        print("Alle kleuren uit, verbinding sluiten.")
        lamp.off()
        pins.close()
