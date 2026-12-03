"""DIAGNOSE: zet de uitgangen LANGZAAM aan en uit, zodat je ze met een multimeter kunt meten.

Starten (op de RevPi, in de map src):

    sudo python3 -m picker.stepper.diagnose

Meet met de multimeter (DC-spanning) TUSSEN de klem van de uitgang en de 0 V
(min) van de 24 V-voeding van de RevPi. Verwacht:

    uitgang AAN  ->  ongeveer 24 V
    uitgang UIT  ->  ongeveer 0 V

Het script doet achter elkaar:
    1. ENABLE  5 s aan, 5 s uit
    2. DIR     5 s aan, 5 s uit
    3. STEP    5 s aan, 5 s uit
    4. Driver aan, en 10 stappen heel langzaam (1 per seconde). Bij elke stap
       moet de motor een klein tikje maken, en moet de meter 24 V tonen.
De uitgangen komen uit instellingen.py. Stoppen kan altijd met Ctrl+C.
"""

from __future__ import annotations

import time

from . import instellingen as cfg
from .driver import RevPiPins


def show(text: str) -> None:
    print(text, flush=True)


def hold_output(pins: RevPiPins, name: str, label: str, seconds: float = 5) -> None:
    """Zet één uitgang `seconds` aan en daarna `seconds` uit."""
    show(f"\n--- {label} ({name}) ---")
    pins.write(name, True)
    pins.flush()
    show(f"    {name} staat nu AAN: meet ~24 V. Lampje {name} op de DIO brandt. ({seconds:g} s)")
    time.sleep(seconds)
    pins.write(name, False)
    pins.flush()
    show(f"    {name} staat nu UIT: meet ~0 V. Lampje is uit. ({seconds:g} s)")
    time.sleep(seconds)


def slow_steps(pins: RevPiPins, count: int = 10) -> None:
    """Driver aan en `count` stappen van 1 per seconde (0,5 s aan, 0,5 s uit)."""
    show("\n--- Langzame stappen ---")
    if cfg.ENABLE_UITGANG:
        pins.write(cfg.ENABLE_UITGANG, cfg.DRIVER_AAN_ALS_ENABLE_AAN)
        show(f"    Driver aan ({cfg.ENABLE_UITGANG} = {'AAN' if cfg.DRIVER_AAN_ALS_ENABLE_AAN else 'UIT'}). "
             "De motoras hoort nu vast te zitten.")
    pins.write(cfg.DIR_UITGANG, True)
    pins.flush()
    time.sleep(1)
    for i in range(1, count + 1):
        pins.write(cfg.STEP_UITGANG, True)
        pins.flush()
        show(f"    stap {i}/{count}: {cfg.STEP_UITGANG} AAN (~24 V) -> motor maakt een tikje")
        time.sleep(0.5)
        pins.write(cfg.STEP_UITGANG, False)
        pins.flush()
        time.sleep(0.5)


def main() -> None:
    show("DIAGNOSE stappenmotor: uitgangen langzaam schakelen.")
    show(f"STEP={cfg.STEP_UITGANG}  DIR={cfg.DIR_UITGANG}  ENABLE={cfg.ENABLE_UITGANG or '-'}")
    show("Meet tussen de klem en de 0 V (min) van de 24 V-voeding van de RevPi.")

    pins = RevPiPins()
    used = [n for n in (cfg.STEP_UITGANG, cfg.DIR_UITGANG, cfg.ENABLE_UITGANG) if n]
    pins.check(*used)
    cycle = pins.bus_cycle_ms()
    show(f"Buscyclus RevPi: {cycle:g} ms" if cycle is not None else "Buscyclus RevPi: onbekend")

    try:
        if cfg.ENABLE_UITGANG:
            hold_output(pins, cfg.ENABLE_UITGANG, "1. ENABLE")
        hold_output(pins, cfg.DIR_UITGANG, "2. DIR")
        hold_output(pins, cfg.STEP_UITGANG, "3. STEP")
        slow_steps(pins)
        show("\nKlaar.")
    except KeyboardInterrupt:
        show("\nGestopt met Ctrl+C.")
    finally:
        for name in used:
            pins.write(name, False)
        pins.flush()
        pins.close()
        show("Alle uitgangen uit.")


if __name__ == "__main__":
    main()
