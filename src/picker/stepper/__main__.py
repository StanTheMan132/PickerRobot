"""Test: kan de stappenmotor een bepaalde afstand naar links of naar rechts?

Gebruik (op de RevPi):

    python -m picker.stepper links 200             200 stappen naar links
    python -m picker.stepper rechts 200            200 stappen naar rechts
    python -m picker.stepper heen-en-terug 400     400 naar links, dan 400 terug naar rechts

Afstand in millimeters in plaats van stappen (stappen per mm hangt af van de
DIP-switches van de driver en de overbrenging):

    python -m picker.stepper links 10 --mm --stappen-per-mm 8

Gaat de motor de verkeerde kant op? Voeg --links-omdraaien toe.

Met de CL57Y: sluit ALM aan op een ingang en geef die op met --alarm-ingang
(I_9 heet "axis_fault" in config/io_map.toml). De test stopt dan zodra de
driver meldt dat de motor zijn positie niet haalt.

Tegen de RevPi Commander-simulator:

    python -m picker.stepper links 20 --procimg pictory/sim.img --rsc pictory/sim.rsc

Bedrading: de RevPi-uitgangen geven 24 V. Kijk in de handleiding van de driver
of PUL/DIR/ENA 24 V aankunnen. Houd de noodstop binnen handbereik.
"""

from __future__ import annotations

import argparse
import time

from .driver import DriverAlarm, RevPiPins, StepperDriver


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="python -m picker.stepper",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    # Wat moet de test doen?
    p.add_argument("richting", choices=["links", "rechts", "heen-en-terug"], help="welke kant op")
    p.add_argument("afstand", type=float, help="hoeveel stappen (of mm met --mm)")
    p.add_argument("--mm", action="store_true", help="afstand is in millimeters in plaats van stappen")
    p.add_argument("--stappen-per-mm", type=float, help="nodig bij --mm")
    p.add_argument("--snelheid", type=float, default=20.0, help="stappen per seconde (standaard 20, max ~50)")
    p.add_argument("--links-omdraaien", action="store_true", help="links en rechts omwisselen")

    # Aansluitingen op de RevPi (standaard de vrije uitgangen uit config/io_map.toml)
    p.add_argument("--step", default="O_12", help="uitgang voor STEP/PUL (standaard O_12)")
    p.add_argument("--dir", default="O_13", help="uitgang voor DIR (standaard O_13)")
    p.add_argument("--enable", default="O_14", help="uitgang voor ENA (standaard O_14), lege tekst = niet aangesloten")
    p.add_argument("--enable-omgekeerd", action="store_true", help="driver staat aan als ENA-uitgang UIT is")
    p.add_argument("--alarm-ingang", help="ingang waar ALM van de driver op zit, bijv. I_9")
    p.add_argument("--alarm-laag", action="store_true", help="alarm = ingang UIT (in plaats van AAN)")
    p.add_argument("--stop-ingang", help="ingang die de beweging stopt, bijv. eindschakelaar I_5")
    p.add_argument("--puls-ms", type=float, default=10.0, help="hoe lang een stappuls aan is (standaard 10 ms)")

    # Simulator in plaats van echte hardware
    p.add_argument("--procimg", help="procesbeeld van de simulator")
    p.add_argument("--rsc", help="piCtory-configuratie van de simulator (.rsc)")
    return p.parse_args()


def to_steps(args: argparse.Namespace) -> int:
    """Reken de opgegeven afstand om naar een geheel aantal stappen."""
    if not args.mm:
        return round(args.afstand)
    if not args.stappen_per_mm:
        raise SystemExit("Bij --mm moet je ook --stappen-per-mm opgeven.")
    return round(args.afstand * args.stappen_per_mm)


def describe(steps: int, args: argparse.Namespace) -> str:
    """'200 stappen' of '200 stappen (25.0 mm)' voor in de meldingen."""
    if args.mm:
        return f"{steps} stappen ({steps / args.stappen_per_mm:.1f} mm)"
    return f"{steps} stappen"


def run_move(motor: StepperDriver, side: str, steps: int, args: argparse.Namespace) -> bool:
    """Eén beweging naar links of rechts, met uitleg. Geeft True terug als alle stappen gezet zijn."""
    duration = steps / args.snelheid
    print(f"\n>>> Beweging naar {side.upper()}: {describe(steps, args)} met {args.snelheid:g} stappen/s")
    print(f"    Verwachte duur: {duration:.1f} s")

    move = motor.move_left if side == "links" else motor.move_right
    t0 = time.monotonic()
    done = move(steps, args.snelheid, stop_input=args.stop_ingang)
    dt = time.monotonic() - t0

    if done == steps:
        print(f"    OK: {describe(done, args)} gezet in {dt:.1f} s.")
        return True
    print(f"    GESTOPT na {describe(done, args)}: stop-ingang {args.stop_ingang} werd actief.")
    return False


def main() -> None:
    args = parse_args()
    steps = to_steps(args)
    if steps <= 0:
        raise SystemExit("De afstand moet groter zijn dan 0.")

    # --- Stap 1: verbinding met de RevPi maken en controleren of alle I/O bestaat ---
    print("Verbinden met de RevPi ..." if not args.procimg else "Verbinden met de simulator ...")
    pins = RevPiPins(procimg=args.procimg, configrsc=args.rsc)
    used = [n for n in (args.step, args.dir, args.enable, args.stop_ingang, args.alarm_ingang) if n]
    pins.check(*used)
    print(f"    STEP={args.step}  DIR={args.dir}  ENABLE={args.enable or '-'}  "
          f"ALARM={args.alarm_ingang or '-'}  STOP={args.stop_ingang or '-'}")

    motor = StepperDriver(
        pins,
        step=args.step,
        direction=args.dir,
        enable=args.enable or None,
        enable_inverted=args.enable_omgekeerd,
        alarm_input=args.alarm_ingang,
        alarm_level=not args.alarm_laag,
        left_is_dir_high=not args.links_omdraaien,
        pulse_s=args.puls_ms / 1000,
    )

    try:
        # --- Stap 2: korte pauze, zodat je nog kunt annuleren ---
        print("\nDe motor gaat zo bewegen. Druk op Ctrl+C om te annuleren.")
        for s in (3, 2, 1):
            print(f"    {s} ...")
            time.sleep(1)

        # --- Stap 3: driver aanzetten en controleren dat hij niet al in alarm staat ---
        print("\nDriver aanzetten (ENABLE) ...")
        motor.enable(True)
        time.sleep(0.1)  # de driver even tijd geven om stroom op de motor te zetten
        if motor.in_alarm():
            print(f"    FOUT: de driver staat al in alarm ({args.alarm_ingang}) voordat we bewegen.")
            print("    Controleer de bedrading, probeer --alarm-laag, of reset de driver.")
            return
        print("    Driver staat aan, geen alarm.")

        # --- Stap 4: de beweging(en) uitvoeren ---
        if args.richting == "heen-en-terug":
            # Eerst naar links, dan hetzelfde aantal terug naar rechts: de motor
            # hoort weer op het startpunt te staan. Kijk of dat zo is.
            ok = run_move(motor, "links", steps, args)
            if ok:
                time.sleep(0.5)
                ok = run_move(motor, "rechts", steps, args)
            if ok:
                print("\nKlaar. De motor hoort nu weer op de startpositie te staan; controleer dit met het oog.")
        else:
            ok = run_move(motor, args.richting, steps, args)

        print("\nTEST GESLAAGD" if ok else "\nTEST NIET VOLLEDIG (zie hierboven)")

    except DriverAlarm as e:
        # De closed-loop driver meldt dat de motor zijn positie niet haalde
        # (geblokkeerd, te zwaar, te snel) of een andere fout.
        print(f"\n    DRIVER-ALARM na {abs(e.steps_done)} stappen: de motor kon niet volgen of de driver geeft een fout.")
        print("TEST MISLUKT")
    except KeyboardInterrupt:
        print("\nGeannuleerd met Ctrl+C.")
    finally:
        # --- Stap 5: altijd veilig afsluiten, ook bij een fout of Ctrl+C ---
        print("Driver uitzetten en verbinding sluiten.")
        motor.off()
        pins.close()


if __name__ == "__main__":
    main()
