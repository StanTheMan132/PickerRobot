"""TEST: uitgangen op een ingang en uitgangen op tijd.

Starten met start_pinnen.py.
Instellingen (instellingen.py): INGANG, KNOP_WERKING, OP_INGANG, OP_TIJD, AAN_TIJD, UIT_TIJD,
KIJK_INTERVAL, DENDER_TIJD, STAPPENMOTOR, STAPPENMOTOR_HERHALEN.

Drie dingen tegelijk, los van elkaar:
    - OP_INGANG (O_4, O_7): bediend met de knop op INGANG (I_4):
        KNOP_WERKING "wisselen":   druk = aan, nog een keer drukken = uit
        KNOP_WERKING "vasthouden": aan zolang de knop ingedrukt is
    - OP_TIJD:              AAN_TIJD s aan, UIT_TIJD s uit, steeds opnieuw.
    - de stappenmotor:      heen en terug (stappenmotor.py), als STAPPENMOTOR = True.

Wat de test doet, van boven naar beneden (zie main() onderaan):
    1. Verbinding maken met de RevPi en de in- en uitgangen controleren.
    2. Alle uitgangen uit, aftellen van 3 naar 1.
    3. De stappenmotor starten (eigen thread).
    4. Elke KIJK_INTERVAL s: ingang lezen en uitgangen bijwerken. Tot je het programma stopt.
    5. Motor stoppen, driver uit, alle uitgangen uit.
       Dit gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop.
"""

from __future__ import annotations

import threading
import time
from typing import Callable

from picker.stepper import heen_terug
from picker.stepper.driver import Pins, RevPiPins
from picker.stepper.opstart import check_pulse_reaches_terminal, stop_when_plc_stops

from . import instellingen as cfg
from .stappenmotor import SharedPins, check_no_overlap, motor_terminals, start_motor


# =============================================================================
#  DE UITGANGEN
# =============================================================================

def switch_all(pins: Pins, outputs: list[str], on: bool) -> None:
    """Zet alle uitgangen tegelijk aan of uit."""
    for output in outputs:
        pins.write(output, on)
    pins.flush()


def names(outputs: list[str]) -> str:
    return " + ".join(outputs) if outputs else "-"


def timer_on(elapsed_s: float, on_s: float, off_s: float) -> bool:
    """Staat de tijd-uitgang aan, ``elapsed_s`` seconden na de start? Begint met AAN."""
    return elapsed_s % (on_s + off_s) < on_s


class Button:
    """De knop op de ingang, met ontdendering.

    Een knop "dendert": bij één druk springt het contact een paar keer aan en uit.
    Een nieuwe druk telt pas als de vorige minstens ``debounce_s`` geleden was.
    """

    def __init__(self, mode: str, debounce_s: float) -> None:
        self.mode = mode  # "wisselen" of "vasthouden"
        self.debounce_s = debounce_s
        self.on = False  # stand van de uitgangen
        self._pressed_before = False
        self._last_press = None

    def update(self, pressed: bool, now: float) -> bool:
        """Geef de knop door; geeft terug of de uitgangen aan moeten."""
        if self.mode == "vasthouden":
            self.on = pressed
        elif pressed and not self._pressed_before:  # net ingedrukt
            if self._last_press is None or now - self._last_press >= self.debounce_s:
                self.on = not self.on
            self._last_press = now
        self._pressed_before = pressed
        return self.on


def run(
    pins: Pins,
    input_name: str,
    follow: list[str],
    timed: list[str],
    on_s: float,
    off_s: float,
    interval_s: float,
    button: Button | None = None,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
    keep_going: Callable[[], bool] = lambda: True,
) -> None:
    """Werk de uitgangen bij tot ``keep_going()`` False geeft (normaal: nooit, tot PLC-stop)."""
    button = button or Button("wisselen", 0.2)
    start = clock()
    follow_was = timer_was = None
    while keep_going():
        now = clock()
        follow_on = button.update(pins.read(input_name), now)
        timer = timer_on(now - start, on_s, off_s)

        if follow_on != follow_was and follow_was is not None:
            say(f">>> knop {input_name}: {names(follow)} {'AAN' if follow_on else 'UIT'}")
        if timer != timer_was:
            seconds = on_s if timer else off_s
            say(f"    {names(timed)} {'AAN' if timer else 'UIT'} ({seconds:g} s)")
        if follow_on != follow_was or timer != timer_was:
            for output in follow:
                pins.write(output, follow_on)
            for output in timed:
                pins.write(output, timer)
            pins.flush()
        follow_was, timer_was = follow_on, timer
        sleep(interval_s)


# =============================================================================
#  INSTELLINGEN CONTROLEREN
# =============================================================================

def _is_terminal(name, prefix: str) -> bool:
    return isinstance(name, str) and name.startswith(prefix) and name[len(prefix):].isdigit()


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    if not _is_terminal(cfg.INGANG, "I_"):
        raise SystemExit(f'INGANG moet een klem zijn zoals "I_4", niet {cfg.INGANG!r}.')
    for lijst in ("OP_INGANG", "OP_TIJD"):
        value = getattr(cfg, lijst)
        if not isinstance(value, list) or not all(_is_terminal(o, "O_") for o in value):
            raise SystemExit(f'{lijst} moet een lijst met klemmen zijn, bijv. ["O_4"] (of []), niet {value!r}.')
    dubbel = sorted(set(cfg.OP_INGANG) & set(cfg.OP_TIJD))
    if dubbel:
        raise SystemExit(f"{', '.join(dubbel)} staat zowel in OP_INGANG als in OP_TIJD.")
    if cfg.AAN_TIJD <= 0 or cfg.UIT_TIJD < 0:
        raise SystemExit("AAN_TIJD moet groter dan 0 zijn en UIT_TIJD mag niet negatief zijn.")
    if cfg.KIJK_INTERVAL <= 0:
        raise SystemExit("KIJK_INTERVAL moet groter dan 0 zijn.")
    if cfg.KNOP_WERKING not in ("wisselen", "vasthouden"):
        raise SystemExit(f'KNOP_WERKING moet "wisselen" of "vasthouden" zijn, niet {cfg.KNOP_WERKING!r}.')
    if cfg.DENDER_TIJD < 0:
        raise SystemExit("DENDER_TIJD mag niet negatief zijn.")
    if cfg.STAPPENMOTOR:
        heen_terug.check_settings()  # rondjes, richting, wachttijd uit picker/stepper/instellingen.py
        check_no_overlap([cfg.INGANG, *cfg.OP_INGANG, *cfg.OP_TIJD])


# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 4 ACHTER ELKAAR
# =============================================================================

def count_down() -> None:
    print("\nDe test begint zo. Druk op Ctrl+C om te annuleren.")
    for second in (3, 2, 1):
        print(f"    {second} ...")
        time.sleep(1)


def main() -> None:
    print("=== TEST: UITGANGEN OP INGANG EN OP TIJD + STAPPENMOTOR ===")
    check_settings()
    stop_when_plc_stops()

    # Stap 1: verbinding maken
    print("Verbinden met de RevPi ...")
    revpi = RevPiPins()
    alle = cfg.OP_INGANG + cfg.OP_TIJD
    revpi.check(cfg.INGANG, *alle, *(motor_terminals() if cfg.STAPPENMOTOR else ()))
    if cfg.STAPPENMOTOR:
        check_pulse_reaches_terminal(revpi)
    pins = SharedPins(revpi)  # knop-lus en motor delen de verbinding
    if cfg.KNOP_WERKING == "wisselen":
        print(f"    knop {cfg.INGANG}: drukken = {names(cfg.OP_INGANG)} aan, nog een keer = uit")
    else:
        print(f"    knop {cfg.INGANG}: {names(cfg.OP_INGANG)} aan zolang de knop ingedrukt is")
    print(f"    {names(cfg.OP_TIJD)} {cfg.AAN_TIJD:g} s aan / {cfg.UIT_TIJD:g} s uit")
    if cfg.STAPPENMOTOR:
        print(f"    stappenmotor: {', '.join(sorted(motor_terminals()))}, "
              f"heen-en-terug {'steeds opnieuw' if cfg.STAPPENMOTOR_HERHALEN else 'een keer'}")

    stop = threading.Event()
    motor = thread = None
    try:
        # Stap 2: alles uit, aftellen
        switch_all(pins, alle, False)
        count_down()

        # Stap 3: de stappenmotor in een eigen thread
        if cfg.STAPPENMOTOR:
            thread, motor = start_motor(pins, stop, cfg.STAPPENMOTOR_HERHALEN)

        # Stap 4: knop en uitgangen, tot het programma gestopt wordt
        print("Stop het PLC-programma (of Ctrl+C) om te stoppen.\n")
        run(pins, cfg.INGANG, cfg.OP_INGANG, cfg.OP_TIJD, cfg.AAN_TIJD, cfg.UIT_TIJD, cfg.KIJK_INTERVAL,
            Button(cfg.KNOP_WERKING, cfg.DENDER_TIJD))
    except KeyboardInterrupt:
        print("\nGestopt (Ctrl+C of PLC-programma gestopt).")
    finally:
        # Stap 5: altijd netjes afsluiten
        stop.set()
        if thread is not None:
            print("Stappenmotor stoppen ...")
            thread.join(timeout=2)
        if motor is not None:
            print("Driver uitzetten.")
            motor.pins = pins  # MotorPins zou na stop een fout geven
            motor.off()
        print("Alle uitgangen uit, verbinding sluiten.")
        switch_all(pins, alle, False)
        revpi.close()
