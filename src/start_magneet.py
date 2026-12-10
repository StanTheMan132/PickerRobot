"""STARTBESTAND VOOR REVPI COMMANDER (PLC-programma): ELEKTROMAGNEET-TEST (PWM).

Kies DIT bestand als startprogramma in RevPi Commander.
Het start de test uit picker/magneet/ die bij WELKE_TEST staat ("sterkte" of "piek-houd").
Instellingen: picker/magneet/instellingen.py.

Upload dit bestand SAMEN met de map picker/ (ze moeten naast elkaar staan).
"""

import sys
from pathlib import Path

# Elke melding meteen naar het PLC-log schrijven (anders houdt Python ze even vast).
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

# Zorg dat Python de map picker/ naast dit bestand kan vinden.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from picker.magneet.__main__ import main  # noqa: E402

main()
