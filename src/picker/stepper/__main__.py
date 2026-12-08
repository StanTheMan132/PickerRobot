"""Start de stappenmotor-test die in instellingen.py bij WELKE_TEST staat.

Starten (op de RevPi):

    python3 -m picker.stepper          in een terminal (vanuit de map src)
    start_stepper.py                   als startprogramma in RevPi Commander

De tests:
    "heen-en-terug"  -> heen_terug.py  (rondjes of pulsen heen, wachten, terug)
    "positie"        -> positie.py     (van 0 mm langs de POSITIES en terug)
    "trilmotor"      -> trilmotor.py   (trilmotor een paar keer aan en uit)
"""

from __future__ import annotations

from . import instellingen as cfg


def main() -> None:
    if cfg.WELKE_TEST == "positie":
        from .positie import main as run_test
    elif cfg.WELKE_TEST == "heen-en-terug":
        from .heen_terug import main as run_test
    elif cfg.WELKE_TEST == "trilmotor":
        from .trilmotor import main as run_test
    else:
        raise SystemExit(
            f'WELKE_TEST moet "positie", "heen-en-terug" of "trilmotor" zijn, niet {cfg.WELKE_TEST!r}.'
        )
    run_test()


if __name__ == "__main__":
    main()
