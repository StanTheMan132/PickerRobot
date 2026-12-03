"""Stappenmotor aansturen via de digitale uitgangen van de RevPi (STEP/DIR/ENABLE).

Testcode voor op de werkbank, nog geen productiecode.

Hoe een step/dir-driver werkt
-----------------------------
- STEP (ook PUL genoemd): elke puls (uitgang even aan, dan weer uit) = 1 stap.
- DIR: bepaalt de draairichting. Aan = de ene kant op, uit = de andere kant op.
- ENABLE (ENA): zet de driver aan of uit. Uit = motor is stroomloos en vrij te draaien.
- ALM (alarm): uitgang van de driver die aangeeft dat er iets mis is.

Encoder (CL57Y)
---------------
De CL57Y is een closed-loop driver: de encoder van de motor zit op de driver.
De driver telt zelf de stappen en corrigeert gemiste stappen. De RevPi ziet de
encoderpulsen niet; wat terugkomt is alleen het alarmsignaal (ALM) als de
motor zijn positie echt niet kan halen.

Snelheid
--------
De RevPi zet zijn uitgangen maar eens per piBridge-buscyclus om (ongeveer
5-10 ms). Een kortere puls kan helemaal verloren gaan. Daarom is een puls
standaard 10 ms aan en minstens 10 ms uit: maximaal ~50 stappen per seconde.
Genoeg om te testen, niet voor de echte machine.
"""

from __future__ import annotations

import time
from typing import Callable, Protocol


class Pins(Protocol):
    """Alles wat de driver van de I/O nodig heeft. In tests vervangen door nep-I/O."""

    def read(self, name: str) -> bool: ...
    def write(self, name: str, value: bool) -> None: ...
    def flush(self) -> None:
        """Stuur de geschreven uitgangen nu echt naar de hardware."""
        ...


class RevPiPins:
    """Echte RevPi (of de RevPi Commander-simulator) via revpimodio2.

    autorefresh staat UIT: wij bepalen zelf wanneer de uitgangen naar de
    hardware gaan (met flush). Zo weten we precies wanneer een puls begint
    en eindigt.
    """

    def __init__(self, procimg: str | None = None, configrsc: str | None = None) -> None:
        import revpimodio2  # pas hier importeren: de unit tests hebben het niet nodig

        kwargs = {}
        if procimg:
            kwargs["procimg"] = procimg
        if configrsc:
            kwargs["configrsc"] = configrsc
        self._rpi = revpimodio2.RevPiModIO(autorefresh=False, **kwargs)

    def check(self, *names: str) -> None:
        """Controleer of alle opgegeven I/O-namen (O_12, I_9, ...) bestaan in piCtory."""
        known = {io.name for io in self._rpi.io}
        missing = [n for n in names if n not in known]
        if missing:
            raise KeyError(f"onbekende I/O in de piCtory-configuratie: {', '.join(missing)}")

    def read(self, name: str) -> bool:
        self._rpi.readprocimg()  # eerst de actuele ingangen ophalen
        return bool(self._rpi.io[name].value)

    def write(self, name: str, value: bool) -> None:
        self._rpi.io[name].value = bool(value)  # staat nu klaar, nog niet verstuurd

    def flush(self) -> None:
        self._rpi.writeprocimg()  # nu gaan de uitgangen echt om

    def close(self) -> None:
        self._rpi.exit()


class DriverAlarm(RuntimeError):
    """De driver meldt een fout (positiefout, overstroom, ...). Bevat hoeveel stappen er gezet zijn."""

    def __init__(self, steps_done: int) -> None:
        super().__init__(f"driver-alarm na {steps_done} stappen")
        self.steps_done = steps_done


class StepperDriver:
    """Eén step/dir-driver (bijv. CL57Y) aangesloten op digitale uitgangen van de RevPi."""

    def __init__(
        self,
        pins: Pins,
        step: str,
        direction: str,
        enable: str | None = None,
        *,
        enable_inverted: bool = False,
        alarm_input: str | None = None,
        alarm_level: bool = True,
        left_is_dir_high: bool = True,
        pulse_s: float = 0.010,
        dir_setup_s: float = 0.010,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.pins = pins
        self.step_pin = step  # uitgang voor de stappulsen (PUL)
        self.dir_pin = direction  # uitgang voor de richting (DIR)
        self.enable_pin = enable  # uitgang voor driver aan/uit (ENA), mag None zijn
        self.enable_inverted = enable_inverted  # True: driver staat AAN als de uitgang UIT is
        self.alarm_input = alarm_input  # ingang waar ALM op zit, mag None zijn
        self.alarm_level = alarm_level  # welke waarde van die ingang "alarm" betekent
        self.left_is_dir_high = left_is_dir_high  # welke DIR-stand "links" is (hangt af van bedrading)
        self.pulse_s = pulse_s  # hoe lang een stappuls aan blijft
        self.dir_setup_s = dir_setup_s  # wachttijd na het zetten van DIR, voor de eerste puls
        self._sleep = sleep
        self._clock = clock

    def enable(self, on: bool) -> None:
        """Driver aan (motor krijgt stroom en houdt positie vast) of uit (motor vrij)."""
        if self.enable_pin:
            self.pins.write(self.enable_pin, on != self.enable_inverted)
            self.pins.flush()

    def in_alarm(self) -> bool:
        """True als de driver op dit moment een alarm geeft."""
        return bool(self.alarm_input) and self.pins.read(self.alarm_input) == self.alarm_level

    def move_left(self, steps: int, rate_hz: float, **kwargs) -> int:
        """Beweeg ``steps`` stappen naar links. Geeft terug hoeveel stappen er gezet zijn."""
        dir_high = self.left_is_dir_high
        return abs(self.move(steps if dir_high else -steps, rate_hz, **kwargs))

    def move_right(self, steps: int, rate_hz: float, **kwargs) -> int:
        """Beweeg ``steps`` stappen naar rechts. Geeft terug hoeveel stappen er gezet zijn."""
        dir_high = not self.left_is_dir_high
        return abs(self.move(steps if dir_high else -steps, rate_hz, **kwargs))

    def move(self, steps: int, rate_hz: float, stop_input: str | None = None, stop_level: bool = True) -> int:
        """Zet ``steps`` stappen. Positief = DIR aan, negatief = DIR uit.

        Wacht tot de beweging klaar is en geeft het aantal gezette stappen terug
        (met hetzelfde teken). Stopt eerder als ``stop_input`` de waarde
        ``stop_level`` heeft (bijv. een eindschakelaar). Geeft een DriverAlarm
        als de driver een alarm meldt.
        """
        sign = 1 if steps >= 0 else -1

        # 1. Controleer of de gevraagde snelheid haalbaar is met deze pulslengte.
        #    Eén stap = puls aan + puls uit, dus minstens 2x pulse_s per stap.
        if rate_hz <= 0:
            raise ValueError("snelheid (rate_hz) moet groter zijn dan 0")
        period = 1.0 / rate_hz  # tijd per stap in seconden
        if period < 2 * self.pulse_s:
            raise ValueError(
                f"{rate_hz} stappen/s is te snel voor een puls van {self.pulse_s * 1000:.0f} ms "
                f"(maximaal {1 / (2 * self.pulse_s):.0f} stappen/s)"
            )

        # 2. Zet de richting en wacht even, zodat de driver DIR gezien heeft
        #    voordat de eerste stappuls komt.
        self.pins.write(self.dir_pin, steps >= 0)
        self.pins.flush()
        self._sleep(self.dir_setup_s)

        # 3. Geef de stappulsen, één voor één.
        done = 0
        for _ in range(abs(steps)):
            # Vóór elke stap: staat de driver in alarm? Dan direct stoppen.
            if self.in_alarm():
                raise DriverAlarm(sign * done)
            # Vóór elke stap: is de stop-ingang (eindschakelaar) geraakt? Dan netjes stoppen.
            if stop_input and self.pins.read(stop_input) == stop_level:
                break
            t0 = self._clock()
            self.pins.write(self.step_pin, True)  # puls aan ...
            self.pins.flush()
            self._sleep(self.pulse_s)  # ... even vasthouden ...
            self.pins.write(self.step_pin, False)  # ... en weer uit = 1 stap
            self.pins.flush()
            # Wacht de rest van de stapperiode, zodat de snelheid klopt.
            remaining = period - (self._clock() - t0)
            if remaining > 0:
                self._sleep(remaining)
            done += 1

        # 4. Klaar met pulsen. De closed-loop driver kan nog even bijregelen:
        #    kort wachten en dan nog één keer kijken of er een alarm is.
        if self.alarm_input:
            self._sleep(self.dir_setup_s)
            if self.in_alarm():
                raise DriverAlarm(sign * done)
        return sign * done

    def off(self) -> None:
        """Veilige stand: STEP uit en driver uitgeschakeld. Mag altijd aangeroepen worden."""
        self.pins.write(self.step_pin, False)
        if self.enable_pin:
            self.pins.write(self.enable_pin, self.enable_inverted)
        self.pins.flush()
