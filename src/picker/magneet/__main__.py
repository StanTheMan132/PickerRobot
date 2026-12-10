"""Start de magneet-test die in instellingen.py bij WELKE_TEST staat.

    python3 -m picker.magneet     in een terminal (vanuit de map src)
    start_magneet.py              als startprogramma in RevPi Commander

De tests (allebei in pwm.py):
    "sterkte"    -> magneet na elkaar op verschillende sterktes (PWM %)
    "piek-houd"  -> eerst kort hard (oppakken), dan zachter (vasthouden)
"""

from __future__ import annotations

from .pwm import main

if __name__ == "__main__":
    main()
