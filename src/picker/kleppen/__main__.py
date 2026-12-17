"""Start de kleppen-test die in instellingen.py bij WELKE_TEST staat.

    python3 -m picker.kleppen     in een terminal (vanuit de map src)
    start_kleppen.py              als startprogramma in RevPi Commander

De tests:
    "kleppen"  -> aansturen.py  (kleppen één voor één aan en uit)
    "druk"     -> druk.py       (drukmeter uitlezen via de analoge module)
    "vullen"   -> vullen.py     (lucht geven tot STOP_BIJ_BAR, dan alles uit)
"""

from __future__ import annotations

from . import instellingen as cfg


def main() -> None:
    if cfg.WELKE_TEST == "kleppen":
        from .aansturen import main as run_test
    elif cfg.WELKE_TEST == "druk":
        from .druk import main as run_test
    elif cfg.WELKE_TEST == "vullen":
        from .vullen import main as run_test
    else:
        raise SystemExit(f'WELKE_TEST moet "kleppen", "druk" of "vullen" zijn, niet {cfg.WELKE_TEST!r}.')
    run_test()


if __name__ == "__main__":
    main()
