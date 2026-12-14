"""De stappenmotor, tegelijk met de knop en de uitgangen van de pinnen-test.

De motor draait in een eigen thread (een tweede "draad" in hetzelfde programma),
zodat de knop gewoon blijft werken terwijl de motor pulsen krijgt.

Instellingen van de motor (klemmen, snelheid, rondjes, richting, wachttijd):
picker/stepper/instellingen.py, net als bij de steppertest "heen-en-terug".

Wat de motor doet:
    driver aan -> HEEN -> WACHTTIJD -> TERUG -> WACHTTIJD -> weer HEEN -> ...
    (of één keer heen en terug als STAPPENMOTOR_HERHALEN = False)
"""

from __future__ import annotations

import threading
from typing import Callable

from picker.stepper import instellingen as motor_cfg
from picker.stepper.driver import DriverAlarm, Pins, StepperDriver
from picker.stepper.heen_terug import heen_pulses, move_one_way, other_side, terug_pulses
from picker.stepper.opstart import make_motor, switch_driver_on


# =============================================================================
#  DE I/O DELEN TUSSEN TWEE THREADS
# =============================================================================

class SharedPins:
    """Dezelfde RevPi-verbinding voor de knop-lus én de motor, om de beurt (lock)."""

    def __init__(self, pins: Pins) -> None:
        self.pins = pins
        self.lock = threading.Lock()

    def read(self, name: str) -> bool:
        with self.lock:
            return self.pins.read(name)

    def write(self, name: str, value: bool) -> None:
        with self.lock:
            self.pins.write(name, value)

    def flush(self) -> None:
        with self.lock:
            self.pins.flush()


class MotorStopped(Exception):
    """Het programma stopt: de motor moet nu ophouden, ook midden in een beweging."""


class MotorPins:
    """De I/O zoals de motor hem ziet: na elke puls wordt gekeken of hij moet stoppen."""

    def __init__(self, shared: SharedPins, stop: threading.Event) -> None:
        self.shared = shared
        self.stop = stop

    def read(self, name: str) -> bool:
        return self.shared.read(name)

    def write(self, name: str, value: bool) -> None:
        self.shared.write(name, value)

    def flush(self) -> None:
        self.shared.flush()
        if self.stop.is_set():
            raise MotorStopped


# =============================================================================
#  KLEMMEN CONTROLEREN
# =============================================================================

def motor_terminals() -> set[str]:
    """Alle klemmen die de stappenmotor gebruikt."""
    names = [motor_cfg.STEP_UITGANG, motor_cfg.DIR_UITGANG, motor_cfg.ENABLE_UITGANG,
             motor_cfg.ALARM_INGANG, motor_cfg.STOP_INGANG]
    return {n for n in names if n}


def check_no_overlap(pinnen_terminals: list[str]) -> None:
    """Stop met een melding als de pinnen-test en de motor dezelfde klem gebruiken."""
    overlap = sorted(set(pinnen_terminals) & motor_terminals())
    if overlap:
        raise SystemExit(
            f"FOUT: {', '.join(overlap)} wordt gebruikt door de pinnen-test én door de stappenmotor.\n"
            "Kies een andere klem in picker/pinnen/instellingen.py of picker/stepper/instellingen.py."
        )


# =============================================================================
#  DE MOTOR LATEN DRAAIEN
# =============================================================================

def run_motor(
    motor: StepperDriver,
    stop: threading.Event,
    repeat: bool,
    move: Callable = move_one_way,
    say: Callable[[str], None] = print,
) -> None:
    """Heen, wachten, terug, wachten; steeds opnieuw (repeat) of één keer. Stopt als ``stop`` gezet is."""
    heen, terug = heen_pulses(), terug_pulses()
    heen_side, terug_side = motor_cfg.HEEN_RICHTING, other_side(motor_cfg.HEEN_RICHTING)
    rondje = 0
    while not stop.is_set():
        rondje += 1
        say(f"\n[motor] rondje {rondje}")
        if not move(motor, "HEEN", heen_side, heen):
            return  # eindschakelaar geraakt
        if stop.wait(motor_cfg.WACHTTIJD):
            return
        if terug > 0:
            if not move(motor, "TERUG", terug_side, terug):
                return
            if stop.wait(motor_cfg.WACHTTIJD):
                return
        if not repeat:
            say("[motor] klaar, houdt zijn positie vast")
            return


def motor_thread(motor: StepperDriver, stop: threading.Event, repeat: bool) -> None:
    """Wat de motor-thread doet: driver aan, draaien, en fouten netjes melden."""
    try:
        if not switch_driver_on(motor):
            return
        run_motor(motor, stop, repeat)
    except MotorStopped:
        pass
    except DriverAlarm as alarm:
        print(f"\n[motor] DRIVER-ALARM na {abs(alarm.steps_done)} pulsen: de motor stopt. "
              "De knop blijft werken.")


def start_motor(shared: SharedPins, stop: threading.Event, repeat: bool) -> tuple[threading.Thread, StepperDriver]:
    """Maak de motor en laat hem in een eigen thread draaien."""
    motor = make_motor(MotorPins(shared, stop))
    thread = threading.Thread(target=motor_thread, args=(motor, stop, repeat), name="stappenmotor", daemon=True)
    thread.start()
    return thread, motor
