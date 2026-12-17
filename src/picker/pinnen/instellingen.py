"""
INSTELLINGEN VOOR DE TEST: UITGANGEN OP INGANG EN OP TIJD

Dit is het enige bestand dat je normaal hoeft aan te passen.
Na het aanpassen: opslaan en start_pinnen.py opnieuw starten.

Twee dingen tegelijk, los van elkaar:
    - OP_INGANG: bediend met de knop op INGANG (zie KNOP_WERKING)
    - OP_TIJD:   AAN_TIJD s aan, UIT_TIJD s uit, steeds opnieuw
Let op: in de kleppen-test is O_4 de MAIN klep en O_7 "klep 3".
"""

# Ingang waar de knop op zit.               CONTROLEER: klopt dit met de bedrading?
INGANG = "I_4"

# Wat de knop doet met OP_INGANG:
#   "wisselen"   -> één keer drukken = aan, nog een keer drukken = uit
#   "vasthouden" -> aan zolang je de knop ingedrukt houdt
KNOP_WERKING = "vasthouden"

# Uitgangen die de knop bedient.
OP_INGANG = ["O_4", "O_7"]

# Uitgangen op tijd (O_6 = de trilmotor). [] = geen.
OP_TIJD = ["O_6"]

# Hoeveel seconden OP_TIJD aan staat.
AAN_TIJD = 3

# Hoeveel seconden OP_TIJD uit staat.
UIT_TIJD = 7

# Hoe vaak (in seconden) de knop gelezen wordt. Kleiner = sneller reageren.
KIJK_INTERVAL = 0.05

# Ontdendering: een nieuwe druk telt pas na zoveel seconden. Schakelt één druk
# soms twee keer (aan en meteen weer uit)? Maak dit groter.
DENDER_TIJD = 0.2


# =============================================================================
#  STAPPENMOTOR (tegelijk met de knop)
# =============================================================================

# De stappenmotor laten draaien tijdens deze test? True of False.
# Klemmen, snelheid, rondjes, richting en wachttijd: picker/stepper/instellingen.py
# (dezelfde als de steppertest "heen-en-terug"). Nu: STEP O_12, DIR O_13, ENABLE O_14.
STAPPENMOTOR = False

# True  = heen, wachten, terug, wachten, steeds opnieuw tot je het programma stopt.
# False = één keer heen en terug, daarna houdt de motor zijn positie vast.
STAPPENMOTOR_HERHALEN = True
