"""MAGNEET-TEST: de sterkte van de elektromagneet regelen met PWM.

Starten: start_magneet.py (RevPi Commander) of  python3 -m picker.magneet  (terminal, in de map src).
Instellingen (in picker/magneet/instellingen.py): WELKE_TEST, MAGNEET_UITGANG, UIT_TIJD, HERHALINGEN,
STERKTES, AAN_TIJD (test "sterkte") en PIEK_STERKTE, PIEK_TIJD, HOUD_STERKTE, HOUD_TIJD (test "piek-houd").

De sterkte zetten we niet met de gewone aan/uit-uitgang (O_1) maar met de PWM-waarde
die erbij hoort (PWM_1): een getal van 0 tot 100 %. De DIO schakelt de uitgang dan
zelf heel snel aan en uit. Dat moet in piCtory aanstaan: zie instellingen.py.

Wat de test doet, van boven naar beneden (zie main() onderaan):
    1. Verbinding maken met de RevPi, de klemmen en de PWM-instelling controleren.
       Magneet uit (0 %).
    2. Aftellen van 3 naar 1, zodat je nog kunt annuleren.
    3. "sterkte":   elke sterkte uit STERKTES AAN_TIJD s aan, dan UIT_TIJD s uit.
       "piek-houd": PIEK_STERKTE voor PIEK_TIJD s, HOUD_STERKTE voor HOUD_TIJD s, UIT_TIJD s uit.
    4. Magneet uit (0 %). Dit gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop.
"""

from __future__ import annotations

import time
from typing import Callable, Protocol

from picker.stepper.driver import RevPiPins
from picker.stepper.opstart import stop_when_plc_stops

from . import instellingen as cfg


# =============================================================================
#  DE MAGNEET
# =============================================================================

class PwmPins(Protocol):
    """Wat de magneet van de I/O nodig heeft. In de tests wordt dit vervangen door nep-I/O."""

    def write_value(self, name: str, value: int) -> None: ...
    def flush(self) -> None: ...


def pwm_name(output: str) -> str:
    """De PWM-waarde die bij een uitgang hoort: "O_1" -> "PWM_1"."""
    return "PWM_" + output.split("_")[-1]


def pwm_bit(output: str) -> int:
    """Het bit van deze uitgang in OutputPWMActive: O_1 -> 1, O_2 -> 2, O_3 -> 4, ..."""
    return 1 << (int(output.split("_")[-1]) - 1)


class PwmMagnet:
    """Elektromagneet op een PWM-uitgang van de DIO. Sterkte in procent (0-100)."""

    def __init__(self, pins: PwmPins, output: str) -> None:
        self.pins = pins
        self.output = output
        self.pwm = pwm_name(output)
        self.percent = 0

    def set_percent(self, percent: int) -> None:
        if not 0 <= percent <= 100:
            raise ValueError(f"sterkte moet tussen 0 en 100 % liggen, niet {percent}")
        self.pins.write_value(self.pwm, round(percent))
        self.pins.flush()
        self.percent = round(percent)

    def off(self) -> None:
        self.set_percent(0)


def force_estimate(percent: float) -> float:
    """Ruwe schatting van de kracht (% van max): kracht ~ stroom^2. Alleen ter indicatie."""
    return percent * percent / 100


# =============================================================================
#  DE TESTS
# =============================================================================

def run_strengths(
    magnet: PwmMagnet,
    strengths: list[int],
    on_s: float,
    off_s: float,
    repeats: int = 1,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """TEST "sterkte": elke sterkte ``on_s`` s aan, dan ``off_s`` s uit."""
    steps = [(r, s) for r in range(1, repeats + 1) for s in strengths]
    for i, (r, percent) in enumerate(steps, start=1):
        rep = f" (ronde {r}/{repeats})" if repeats > 1 else ""
        say(f"\n>>> {i}/{len(steps)}{rep}: magneet {percent} % voor {on_s:g} s"
            f"   (geschatte kracht ~{force_estimate(percent):.0f} %)")
        say("    KIJK: pakt hij het onderdeel op? Blijft het hangen?")
        magnet.set_percent(percent)
        sleep(on_s)
        magnet.off()
        say("    magneet UIT")
        if i < len(steps):
            sleep(off_s)


def run_peak_hold(
    magnet: PwmMagnet,
    peak: int,
    peak_s: float,
    hold: int,
    hold_s: float,
    off_s: float,
    repeats: int = 1,
    sleep: Callable[[float], None] = time.sleep,
    say: Callable[[str], None] = print,
) -> None:
    """TEST "piek-houd": kort ``peak`` % (oppakken), dan ``hold`` % (vasthouden), dan uit."""
    for i in range(1, repeats + 1):
        say(f"\n>>> {i}/{repeats}: PIEK {peak} % voor {peak_s:g} s (oppakken)")
        magnet.set_percent(peak)
        sleep(peak_s)
        say(f"    HOUD {hold} % voor {hold_s:g} s (vasthouden)")
        say("    KIJK: blijft het onderdeel hangen nu de magneet zachter staat?")
        magnet.set_percent(hold)
        sleep(hold_s)
        magnet.off()
        say("    magneet UIT")
        if i < repeats:
            sleep(off_s)


# =============================================================================
#  INSTELLINGEN CONTROLEREN
# =============================================================================

def _is_percent(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 100


def check_settings() -> None:
    """Stop met een duidelijke melding als er iets vreemds in instellingen.py staat."""
    if cfg.WELKE_TEST not in ("sterkte", "piek-houd"):
        raise SystemExit(f'WELKE_TEST moet "sterkte" of "piek-houd" zijn, niet {cfg.WELKE_TEST!r}.')
    output = cfg.MAGNEET_UITGANG
    if not isinstance(output, str) or not output.startswith("O_") or not output[2:].isdigit():
        raise SystemExit(f'MAGNEET_UITGANG moet een klem zijn zoals "O_1", niet {output!r}.')
    times = cfg.HERHALINGEN
    if not isinstance(times, int) or isinstance(times, bool) or times < 1:
        raise SystemExit(f"HERHALINGEN moet een heel getal van minstens 1 zijn, niet {times!r}.")
    if cfg.UIT_TIJD < 0:
        raise SystemExit("UIT_TIJD mag niet negatief zijn.")
    if cfg.WELKE_TEST == "sterkte":
        if not cfg.STERKTES or not all(_is_percent(s) for s in cfg.STERKTES):
            raise SystemExit(f"STERKTES moet een lijst met getallen van 0 t/m 100 zijn, niet {cfg.STERKTES!r}.")
        if cfg.AAN_TIJD <= 0:
            raise SystemExit("AAN_TIJD moet groter dan 0 zijn.")
    else:
        if not _is_percent(cfg.PIEK_STERKTE) or not _is_percent(cfg.HOUD_STERKTE):
            raise SystemExit("PIEK_STERKTE en HOUD_STERKTE moeten tussen 0 en 100 % liggen.")
        if cfg.PIEK_TIJD <= 0 or cfg.HOUD_TIJD < 0:
            raise SystemExit("PIEK_TIJD moet groter dan 0 zijn en HOUD_TIJD mag niet negatief zijn.")


def check_pwm_active(pins: RevPiPins, output: str) -> None:
    """Kijk of PWM in piCtory aanstaat voor deze uitgang. Zo niet: stoppen met uitleg."""
    try:
        active = pins.read_value("OutputPWMActive")
        frequency = pins.read_value("OutputPWMFrequency")
    except Exception:
        print("    Kon OutputPWMActive niet lezen; controleer zelf in piCtory of PWM aanstaat.")
        return
    bit = pwm_bit(output)
    if not active & bit:
        raise SystemExit(
            f"FOUT: PWM staat in piCtory UIT voor {output} (OutputPWMActive = {active}).\n"
            f"Zet in piCtory bij de RevPi DIO (Memory) OutputPWMActive op {active | bit} "
            "(of tel het bit van deze uitgang op bij de huidige waarde),\n"
            "sla op als startconfiguratie en kies 'Reset driver'."
        )
    print(f"    PWM staat aan voor {output} (OutputPWMActive = {active}, OutputPWMFrequency = {frequency}).")


# =============================================================================
#  HOOFDPROGRAMMA: STAP 1 T/M 4 ACHTER ELKAAR
# =============================================================================

def count_down() -> None:
    """Geef je 3 seconden om nog te annuleren met Ctrl+C."""
    print("\nDe magneet gaat zo aan. Druk op Ctrl+C om te annuleren.")
    for second in (3, 2, 1):
        print(f"    {second} ...")
        time.sleep(1)


def main() -> None:
    print(f"=== TEST: ELEKTROMAGNEET PWM ({cfg.WELKE_TEST}) ===")
    check_settings()
    stop_when_plc_stops()

    # Stap 1: verbinding maken, magneet uit
    print("Verbinden met de RevPi ...")
    pins = RevPiPins()
    pins.check(cfg.MAGNEET_UITGANG, pwm_name(cfg.MAGNEET_UITGANG))
    check_pwm_active(pins, cfg.MAGNEET_UITGANG)
    magnet = PwmMagnet(pins, cfg.MAGNEET_UITGANG)
    pins.write(cfg.MAGNEET_UITGANG, False)  # gewone uitgang ook uit, voor de zekerheid
    magnet.off()
    print(f"    MAGNEET={cfg.MAGNEET_UITGANG}  sterkte via {magnet.pwm}")

    try:
        # Stap 2: aftellen
        count_down()

        # Stap 3: de test
        if cfg.WELKE_TEST == "sterkte":
            run_strengths(magnet, list(cfg.STERKTES), cfg.AAN_TIJD, cfg.UIT_TIJD, cfg.HERHALINGEN)
        else:
            run_peak_hold(magnet, cfg.PIEK_STERKTE, cfg.PIEK_TIJD, cfg.HOUD_STERKTE,
                          cfg.HOUD_TIJD, cfg.UIT_TIJD, cfg.HERHALINGEN)
        print("\nTEST KLAAR")
        print("Deed de magneet niets? Controleer OutputPWMActive in piCtory, het lampje van "
              f"{cfg.MAGNEET_UITGANG} op de DIO en de bedrading.")
        print("Was de magneet bij elke sterkte even sterk? Dan zit er waarschijnlijk een relais")
        print("tussen dat PWM niet kan volgen: gebruik een MOSFET-module of SSR.")
    except KeyboardInterrupt:
        print("\nGestopt (Ctrl+C of PLC-programma gestopt).")
    finally:
        # Stap 4: altijd netjes afsluiten
        print("Magneet uit (0 %), verbinding sluiten.")
        magnet.off()
        pins.close()
