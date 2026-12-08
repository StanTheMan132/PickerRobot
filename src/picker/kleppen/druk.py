"""DRUK-TEST: de drukmeter (Festo SPTE) uitlezen via de analoge module (RevPi AIO).

Kies deze test met WELKE_TEST = "druk" in picker/kleppen/instellingen.py.
Starten: start_kleppen.py (RevPi Commander) of  python3 -m picker.kleppen  (terminal, in de map src).

Wat de test doet (zie main() onderaan):
    1. Verbinden, eventueel de MAIN klep open (die wordt nooit dichtgezet).
    2. Elke MEET_INTERVAL s de gemeten druk printen, MEET_DUUR s lang
       (of tot Ctrl+C / PLC-stop als MEET_DUUR = None).
"""

from __future__ import annotations

import time
from typing import Callable, Protocol

from picker.stepper.driver import RevPiPins
from picker.stepper.opstart import stop_when_plc_stops

from . import instellingen as cfg


class AnalogInput(Protocol):
    """Wat deze test van de I/O nodig heeft. In de tests vervangen door nep-I/O."""

    def read_value(self, name: str) -> int: ...


def mv_to_bar(mv: int) -> float:
    """Gemeten druk (bar) uit de spanning (mV) van de drukmeter."""
    span = cfg.MEET_MV_BIJ_MAX - cfg.MEET_MV_BIJ_0_BAR
    return (mv - cfg.MEET_MV_BIJ_0_BAR) / span * cfg.MAX_DRUK_BAR


def measure(
    pins: AnalogInput,
    duration_s: float | None,
    interval_s: float,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """Print elke ``interval_s`` s de druk. duration_s None = eindeloos."""
    elapsed = 0.0
    while duration_s is None or elapsed < duration_s:
        mv = pins.read_value(cfg.MEET_INGANG)
        say(f"{elapsed:6.0f} s   {mv_to_bar(mv):5.2f} bar   ({mv / 1000:.2f} V)")
        sleep(interval_s)
        elapsed += interval_s


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    if not cfg.MEET_INGANG:
        raise SystemExit('MEET_INGANG moet een analoge ingang zijn, bijv. "InputValue_1".')
    if cfg.MAX_DRUK_BAR <= 0:
        raise SystemExit("MAX_DRUK_BAR moet groter dan 0 zijn.")
    if cfg.MEET_MV_BIJ_MAX == cfg.MEET_MV_BIJ_0_BAR:
        raise SystemExit("MEET_MV_BIJ_0_BAR en MEET_MV_BIJ_MAX mogen niet gelijk zijn.")
    if cfg.MEET_INTERVAL <= 0 or (cfg.MEET_DUUR is not None and cfg.MEET_DUUR <= 0):
        raise SystemExit("MEET_INTERVAL en MEET_DUUR moeten groter dan 0 zijn.")


def print_input_status(pins: RevPiPins) -> None:
    """De AIO meldt per ingang een status: 0 = goed, anders een fout (bijv. buiten bereik)."""
    status_name = cfg.MEET_INGANG.replace("InputValue_", "InputStatus_")
    if status_name == cfg.MEET_INGANG:
        return
    try:
        status = pins.read_value(status_name)
    except Exception:
        return
    if status == 0:
        print(f"{status_name} = 0 (AIO meldt geen fout)")
    else:
        print(f"LET OP: {status_name} = {status}: de AIO meldt een fout op deze ingang "
              "(geen voeding op de AIO, of signaal buiten het bereik uit piCtory).")


def print_all_inputs(pins: RevPiPins) -> None:
    """Print één keer alle 4 analoge ingangen: zo zie je op welk kanaal het signaal binnenkomt."""
    parts = []
    for n in range(1, 5):
        try:
            parts.append(f"{n}: {pins.read_value(f'InputValue_{n}') / 1000:.2f} V")
        except Exception:
            return  # geen RevPi AIO met de standaardnamen
    print("Alle AIO-ingangen  " + "   ".join(parts))


def main() -> None:
    print("=== TEST: DRUKMETER ===")
    check_settings()
    stop_when_plc_stops()

    pins = RevPiPins()
    pins.check(cfg.MEET_INGANG, *([cfg.MAIN_KLEP_UITGANG] if cfg.DRUK_MAIN_KLEP_OPEN else []))
    if cfg.DRUK_MAIN_KLEP_OPEN:
        pins.write(cfg.MAIN_KLEP_UITGANG, True)
        pins.flush()
    print(f"Ingang {cfg.MEET_INGANG}, bereik 0-{cfg.MAX_DRUK_BAR:g} bar. Stoppen: Ctrl+C of PLC-stop.")
    print_input_status(pins)
    print_all_inputs(pins)

    try:
        measure(pins, cfg.MEET_DUUR, cfg.MEET_INTERVAL)
    except KeyboardInterrupt:
        pass
    finally:
        print("Gestopt.")
        pins.close()
