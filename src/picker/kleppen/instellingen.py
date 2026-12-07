"""
INSTELLINGEN VOOR DE KLEPPEN-TEST (Z-AS / LUCHTDRUK)

Dit is het enige bestand dat je normaal hoeft aan te passen.
Na het aanpassen: opslaan en start_kleppen.py opnieuw starten.
"""


# Doel: kijken of je 1 klep kunt aansturen zonder dat de andere kleppen opengaan.
#
# Opbouw: luchtvoorziening -> MAIN klep (slang op poort 1 en 4) -> 5 kleppen.
# Elke klep is een 5/2-klep:   boven: 4  2        1 = lucht erin (druk)
#                              onder: 5 1 3       2 en 4 = lucht eruit naar de cilinder
#                                                 3 en 5 = ontluchting
#   Spoel UIT -> lucht van 1 naar 2      Spoel AAN -> lucht van 1 naar 4
# Let op: ook een klep die UIT staat geeft dus lucht op poort 2 (als die is aangesloten).
#
# Verloop van de test:
#   1. Alle kleppen uit
#   2. MAIN klep aan (lucht erop). MAIN_WACHTTIJD seconden wachten en KIJKEN:
#      er mag nu nog geen klep omschakelen (geen cilinder beweegt naar poort 4).
#   3. Eén klep aan (KLEP_AAN_TIJD s), weer uit, KLEP_UIT_TIJD s wachten.
#      KIJK: schakelt ALLEEN deze klep om? Dan de volgende klep.
#   4. MAIN klep en alle kleppen uit (gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop)

# Klem van de MAIN klep.            CONTROLEER: klopt dit met de bedrading?
MAIN_KLEP_UITGANG = "O_4"

# De 5 kleppen na de main klep. Elke regel: ("naam", "klem"),
# CONTROLEER: kloppen de klemmen met de bedrading?
KLEPPEN = [
    ("klep 1", "O_5"),
    ("klep 2", "O_6"),
    ("klep 3", "O_7"),
    ("klep 4", "O_8"),
    ("klep 5", "O_9"),
]

# Alleen 1 klep testen? Vul de naam in, bijv. ALLEEN_KLEP = "klep 2".
# None = alle kleppen uit KLEPPEN na elkaar.
ALLEEN_KLEP = None

# Seconden wachten na het aanzetten van de MAIN klep, voor de eerste klep.
MAIN_WACHTTIJD = 5

# Hoeveel seconden een klep aan staat.
KLEP_AAN_TIJD = 3

# Hoeveel seconden wachten na het uitzetten van een klep, voor de volgende.
KLEP_UIT_TIJD = 3
