"""Stappenmotor aansturen via de digitale uitgangen van de RevPi.

Je hoeft dit bestand normaal niet aan te passen: instellingen staan in
instellingen.py.

Hoe een step/dir-driver (CL57Y) werkt
-------------------------------------
- STEP (PUL):  elke puls (uitgang even aan, dan weer uit) = 1 stap.
- DIR:         draairichting. Aan = de ene kant op, uit = de andere kant op.
- ENABLE (ENA): driver aan (motor krijgt stroom) of uit (motor vrij).
- ALM:         de driver zet deze uitgang om als er iets mis is.

De CL57Y heeft een encoder op de motor en corrigeert gemiste stappen zelf.
De RevPi ziet de encoder niet; alleen ALM komt terug als het echt misgaat.

Opbouw van dit bestand
----------------------
1. RevPiPins      - praat met de RevPi: uitgang aan/uit zetten, ingang lezen.
2. DriverAlarm    - de fout die je krijgt als de driver alarm geeft.
3. StepperDriver  - de motor: aanzetten, links/rechts bewegen, uitzetten.
"""

from __future__ import annotations

import time
from typing import Callable, Protocol


# =============================================================================
#  1. VERBINDING MET DE REVPI
# =============================================================================

class Pins(Protocol):
    """Wat de motor van de I/O nodig heeft. In de tests wordt dit vervangen door nep-I/O."""

    def read(self, name: str) -> bool: ...
    def write(self, name: str, value: bool) -> None: ...
    def flush(self) -> None: ...


class RevPiPins:
    """De echte RevPi.

    Een uitgang omzetten gaat in twee stappen:
      write(...)  zet de nieuwe waarde klaar,
      flush()     stuurt alles wat klaarstaat naar de klemmen.
    Zo bepalen we zelf precies wanneer een puls begint en eindigt.
    """

    def __init__(self) -> None:
        import revpimodio2  # pas hier importeren: de unit tests hebben het niet nodig

        # autorefresh=False: de RevPi verstuurt niets vanzelf, alleen bij flush().
        self._rpi = revpimodio2.RevPiModIO(autorefresh=False)

    def check(self, *names: str) -> None:
        """Stop met een duidelijke fout als een I/O-naam niet bestaat in piCtory."""
        known = {io.name for io in self._rpi.io}
        missing = [n for n in names if n not in known]
        if missing:
            raise SystemExit(
                f"FOUT: onbekende I/O in de piCtory-configuratie: {', '.join(missing)}\n"
                f"Deze modules en I/O kent de RevPi:\n{self._known_io_per_module()}\n"
                "Staat de module er niet bij? Sla piCtory op als startconfiguratie en kies 'Reset driver'."
            )

    def _known_io_per_module(self) -> str:
        """Alle modules met hun I/O-namen, zodat je ziet hoe een ingang echt heet."""
        lines = []
        try:
            for device in self._rpi.device:
                names = [io.name for io in device]
                lines.append(f"  {device.name} (positie {device.position}): {', '.join(names)}")
        except Exception:
            lines.append("  " + ", ".join(io.name for io in self._rpi.io))
        return "\n".join(lines)

    def bus_cycle_ms(self) -> float | None:
        """Hoe vaak de RevPi zijn uitgangen echt naar de klemmen stuurt (in ms).

        Een puls die korter is dan dit kan de klem nooit bereiken. None als de
        RevPi dit niet kan melden.
        """
        try:
            self._rpi.readprocimg()
            return float(self._rpi.core.iocycle)
        except Exception:
            return None

    def read(self, name: str) -> bool:
        self._rpi.readprocimg()  # haal de actuele stand van de ingangen op
        return bool(self._rpi.io[name].value)

    def write(self, name: str, value: bool) -> None:
        self._rpi.io[name].value = bool(value)

    def write_value(self, name: str, value: int) -> None:
        """Zet een getal klaar op een uitgang van meer dan 1 bit, bijv. PWM_1 (0-100 %)."""
        self._rpi.io[name].value = int(value)

    def read_value(self, name: str) -> int:
        """Lees een analoge ingang (AIO), bijv. InputValue_1. Standaard in mV of µA."""
        self._rpi.readprocimg()
        return int(self._rpi.io[name].value)

    def flush(self) -> None:
        self._rpi.writeprocimg()

    def close(self) -> None:
        self._rpi.exit()


# =============================================================================
#  2. FOUTMELDING VAN DE DRIVER
# =============================================================================

class DriverAlarm(RuntimeError):
    """De driver geeft alarm (motor geblokkeerd, positiefout, ...).

    steps_done = hoeveel stappen er gezet waren toen het alarm kwam.
    """

    def __init__(self, steps_done: int) -> None:
        super().__init__(f"driver-alarm na {steps_done} stappen")
        self.steps_done = steps_done


# =============================================================================
#  3. DE MOTOR
# =============================================================================

class StepperDriver:
    """Eén stappenmotor met driver, aangesloten op de RevPi.

    Gebruik:
        motor.enable(True)          driver aan
        motor.move_left(400, 20)    400 stappen naar links, 20 stappen per seconde
        motor.move_right(400, 20)   400 stappen naar rechts
        motor.off()                 driver uit (altijd aan het eind)
    """

    def __init__(
        self,
        pins: Pins,
        step: str,
        direction: str,
        enable: str | None = None,
        *,
        enable_inverted: bool = False,  # True: driver is AAN als ENABLE-uitgang UIT is
        alarm_input: str | None = None,  # ingang van ALM, of None
        alarm_level: bool = True,  # welke stand van de alarm-ingang "alarm" betekent
        left_is_dir_high: bool = True,  # welke DIR-stand "links" is
        pulse_s: float = 0.010,  # hoe lang een puls aan blijft (seconden)
        dir_setup_s: float = 0.010,  # wachttijd na het zetten van DIR (seconden)
        sleep: Callable[[float], None] = time.sleep,  # alleen anders in de tests
        clock: Callable[[], float] = time.monotonic,  # alleen anders in de tests
    ) -> None:
        self.pins = pins
        self.step_pin = step
        self.dir_pin = direction
        self.enable_pin = enable
        self.enable_inverted = enable_inverted
        self.alarm_input = alarm_input
        self.alarm_level = alarm_level
        self.left_is_dir_high = left_is_dir_high
        self.pulse_s = pulse_s
        self.dir_setup_s = dir_setup_s
        self._sleep = sleep
        self._clock = clock

    # --- Aan / uit -----------------------------------------------------------

    def enable(self, on: bool) -> None:
        """Driver aan (motor houdt zijn positie vast) of uit (motor draait vrij)."""
        if self.enable_pin:
            self.pins.write(self.enable_pin, on != self.enable_inverted)
            self.pins.flush()

    def off(self) -> None:
        """Veilige stand: geen puls en driver uit. Mag altijd aangeroepen worden."""
        self.pins.write(self.step_pin, False)
        if self.enable_pin:
            self.pins.write(self.enable_pin, self.enable_inverted)
        self.pins.flush()

    def in_alarm(self) -> bool:
        """True als de driver op dit moment alarm geeft."""
        if not self.alarm_input:
            return False
        return self.pins.read(self.alarm_input) == self.alarm_level

    # --- Links / rechts ------------------------------------------------------

    def move_left(self, steps: int, rate_hz: float, stop_input: str | None = None) -> int:
        """Zet ``steps`` stappen naar links. Geeft terug hoeveel stappen er echt gezet zijn."""
        dir_on = self.left_is_dir_high
        return abs(self.move(steps if dir_on else -steps, rate_hz, stop_input))

    def move_right(self, steps: int, rate_hz: float, stop_input: str | None = None) -> int:
        """Zet ``steps`` stappen naar rechts. Geeft terug hoeveel stappen er echt gezet zijn."""
        dir_on = not self.left_is_dir_high
        return abs(self.move(steps if dir_on else -steps, rate_hz, stop_input))

    # --- De beweging zelf ----------------------------------------------------

    def move(self, steps: int, rate_hz: float, stop_input: str | None = None, stop_level: bool = True) -> int:
        """Zet ``steps`` stappen: positief = DIR aan, negatief = DIR uit.

        Geeft het aantal gezette stappen terug (met hetzelfde + of - teken).
        Stopt eerder als ``stop_input`` actief wordt (eindschakelaar).
        Geeft een DriverAlarm als de driver alarm geeft.
        """
        sign = 1 if steps >= 0 else -1
        time_per_step = self._check_speed(rate_hz)
        self._set_direction(dir_on=steps >= 0)

        done = 0
        for _ in range(abs(steps)):
            if self.in_alarm():
                raise DriverAlarm(sign * done)
            if stop_input and self.pins.read(stop_input) == stop_level:
                break  # eindschakelaar geraakt: netjes stoppen
            self._one_step(time_per_step)
            done += 1

        self._check_alarm_after_move(sign * done)
        return sign * done

    # --- Hulpfuncties voor move() --------------------------------------------

    def _check_speed(self, rate_hz: float) -> float:
        """Controleer of de snelheid haalbaar is. Geeft de tijd per stap terug (seconden).

        Eén stap = puls aan + puls uit, dus een stap duurt minstens 2 x de pulslengte.
        """
        if rate_hz <= 0:
            raise ValueError("snelheid moet groter zijn dan 0")
        time_per_step = 1.0 / rate_hz
        if time_per_step < 2 * self.pulse_s:
            max_rate = 1 / (2 * self.pulse_s)
            raise ValueError(f"{rate_hz} stappen/s is te snel; maximaal {max_rate:.0f} stappen/s")
        return time_per_step

    def _set_direction(self, dir_on: bool) -> None:
        """Zet DIR en wacht even, zodat de driver de richting kent vóór de eerste puls."""
        self.pins.write(self.dir_pin, dir_on)
        self.pins.flush()
        self._sleep(self.dir_setup_s)

    def _one_step(self, time_per_step: float) -> None:
        """Eén puls op STEP (aan, even wachten, uit) en wacht tot de stap-tijd om is."""
        start = self._clock()

        self.pins.write(self.step_pin, True)  # puls aan
        self.pins.flush()
        self._sleep(self.pulse_s)
        self.pins.write(self.step_pin, False)  # puls uit
        self.pins.flush()

        time_left = time_per_step - (self._clock() - start)
        if time_left > 0:
            self._sleep(time_left)

    def _check_alarm_after_move(self, steps_done: int) -> None:
        """Na de laatste puls kan de driver nog bijregelen: even wachten, dan nog één keer kijken."""
        if self.alarm_input:
            self._sleep(self.dir_setup_s)
            if self.in_alarm():
                raise DriverAlarm(steps_done)
