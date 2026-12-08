"""KLEPPEN-TEST: luchtkleppen van de z-as, één voor één aansturen.

Starten: start_kleppen.py (RevPi Commander) of  python3 -m picker.kleppen  (terminal, in de map src).
Instellingen (in picker/kleppen/instellingen.py): MAIN_KLEP_UITGANG, KLEPPEN, ALLEEN_KLEP, MAIN_WACHTTIJD,
KLEP_AAN_TIJD, KLEP_UIT_TIJD.

Doel: kijken of je 1 klep kunt aansturen zonder dat de andere kleppen opengaan.

Wat de test doet, van boven naar beneden (zie main() onderaan):
    1. Verbinding maken met de RevPi en de uitgangen controleren.
       De 5 kleppen uit, de MAIN klep meteen AAN (open).
    2. Aftellen van 3 naar 1, zodat je nog kunt annuleren.
    3. MAIN_WACHTTIJD s wachten: nog geen klep mag omschakelen.
    4. Per klep: aan, KLEP_AAN_TIJD s wachten, uit, KLEP_UIT_TIJD s wachten.
       Er staat nooit meer dan 1 klep tegelijk aan.
    5. De 5 kleppen uit. Dit gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop.
       De MAIN klep blijft ALTIJD open: het script zet hem nooit uit.
"""

from __future__ import annotations

import time
from typing import Callable

from picker.stepper.driver import Pins, RevPiPins
from picker.stepper.opstart import count_down, stop_when_plc_stops

from . import instellingen as cfg


# =============================================================================
#  UITGANGEN SCHAKELEN
# =============================================================================

def switch(pins: Pins, output: str, on: bool) -> None:
    """Zet één uitgang aan of uit en stuur het meteen naar de klem."""
    pins.write(output, on)
    pins.flush()


def valves_off(pins: Pins, valves: list[tuple[str, str]]) -> None:
    """Alle kleppen uit. De main klep wordt NIET aangeraakt: die blijft altijd open."""
    for _, output in valves:
        pins.write(output, False)
    pins.flush()


def selected_valves() -> list[tuple[str, str]]:
    """De kleppen die getest worden: alleen ALLEEN_KLEP, of anders alle KLEPPEN."""
    if cfg.ALLEEN_KLEP is None:
        return list(cfg.KLEPPEN)
    return [(name, output) for name, output in cfg.KLEPPEN if name == cfg.ALLEEN_KLEP]


def run_valves_one_by_one(
    pins: Pins,
    valves: list[tuple[str, str]],
    on_s: float,
    off_s: float,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """Zet de kleppen één voor één aan en weer uit. Nooit 2 tegelijk aan."""
    for i, (name, output) in enumerate(valves, start=1):
        say(f"\n>>> {i}/{len(valves)}: {name.upper()} ({output}) AAN voor {on_s:g} s")
        say("    KIJK: schakelt ALLEEN deze klep om? Blijven de andere kleppen in rust?")
        switch(pins, output, True)
        sleep(on_s)
        switch(pins, output, False)
        say(f"    {name} ({output}) UIT")
        if i < len(valves):
            sleep(off_s)


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    if not cfg.MAIN_KLEP_UITGANG:
        raise SystemExit('MAIN_KLEP_UITGANG moet een klem zijn, bijv. "O_4".')
    if not cfg.KLEPPEN:
        raise SystemExit("KLEPPEN is leeg: vul minstens 1 klep in.")
    outputs = [cfg.MAIN_KLEP_UITGANG] + [output for _, output in cfg.KLEPPEN]
    double = sorted({o for o in outputs if outputs.count(o) > 1})
    if double:
        raise SystemExit(f"Deze klem staat bij meer dan 1 klep: {', '.join(double)}.")
    names = [name for name, _ in cfg.KLEPPEN]
    if cfg.ALLEEN_KLEP is not None and cfg.ALLEEN_KLEP not in names:
        raise SystemExit(f"ALLEEN_KLEP {cfg.ALLEEN_KLEP!r} staat niet in KLEPPEN ({', '.join(names)}).")
    if cfg.MAIN_WACHTTIJD < 0 or cfg.KLEP_AAN_TIJD <= 0 or cfg.KLEP_UIT_TIJD < 0:
        raise SystemExit("KLEP_AAN_TIJD moet groter dan 0 zijn; MAIN_WACHTTIJD en KLEP_UIT_TIJD niet negatief.")

# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 5 ACHTER ELKAAR
# =============================================================================

def main() -> None:
    print("=== TEST: KLEPPEN Z-AS / LUCHTDRUK ===")
    check_settings()
    stop_when_plc_stops()
    valves = selected_valves()

    # Stap 1: verbinding maken, kleppen uit, main klep open
    print("Verbinden met de RevPi ...")
    pins = RevPiPins()
    pins.check(cfg.MAIN_KLEP_UITGANG, *[output for _, output in cfg.KLEPPEN])
    print(f"    MAIN={cfg.MAIN_KLEP_UITGANG}  "
          + "  ".join(f"{name}={output}" for name, output in cfg.KLEPPEN))
    print(f"    Te testen: {', '.join(name for name, _ in valves)}")
    valves_off(pins, cfg.KLEPPEN)
    switch(pins, cfg.MAIN_KLEP_UITGANG, True)
    print(f"    MAIN klep ({cfg.MAIN_KLEP_UITGANG}) staat AAN (open) en blijft altijd open.")

    try:
        # Stap 2: aftellen
        count_down()

        # Stap 3: alleen de main klep open, kijken of er niets omschakelt
        print(f"\n>>> Alleen de MAIN klep open. {cfg.MAIN_WACHTTIJD:g} s wachten.")
        print("    KIJK: er mag nu nog GEEN klep omschakelen.")
        time.sleep(cfg.MAIN_WACHTTIJD)

        # Stap 4: kleppen één voor één
        run_valves_one_by_one(pins, valves, cfg.KLEP_AAN_TIJD, cfg.KLEP_UIT_TIJD)
        print("\nTEST KLAAR")
        print("Schakelde er een andere klep mee? Controleer de bedrading van die klem en")
        print("of de klep in KLEPPEN op de juiste klem staat.")
    except KeyboardInterrupt:
        print("\nGestopt (Ctrl+C of PLC-programma gestopt).")
    finally:
        # Stap 5: altijd netjes afsluiten
        print("Alle kleppen uit (MAIN klep blijft open), verbinding sluiten.")
        valves_off(pins, cfg.KLEPPEN)
        pins.close()
