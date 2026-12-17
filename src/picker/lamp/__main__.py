"""Start de lamp-test die in instellingen.py bij WELKE_TEST staat.

    python3 -m picker.lamp     in een terminal (vanuit de map src)
    start_lamp.py              als startprogramma in RevPi Commander

De tests (allemaal in kleuren.py):
    "na-elkaar"  -> rood, geel, groen om de beurt aan
    "knipperen"  -> de kleuren tegelijk aan en uit
    "alles-aan"  -> alle drie de kleuren tegelijk aan
"""

from __future__ import annotations

from .kleuren import main

if __name__ == "__main__":
    main()
