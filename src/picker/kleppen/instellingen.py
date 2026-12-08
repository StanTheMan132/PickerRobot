"""
INSTELLINGEN VOOR DE KLEPPEN-TEST (Z-AS / LUCHTDRUK)

Dit is het enige bestand dat je normaal hoeft aan te passen.
Na het aanpassen: opslaan en start_kleppen.py opnieuw starten.
"""

# Welke test start start_kleppen.py?
#   "kleppen" -> kleppen één voor één aan en uit   (aansturen.py)
#   "druk"    -> drukmeter uitlezen via de analoge module (druk.py), zie onderaan
WELKE_TEST = "druk"  # "kleppen" of "druk"


# =============================================================================
#  TEST "kleppen"
# =============================================================================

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
ALLEEN_KLEP = "klep 1"

# Seconden wachten na het aanzetten van de MAIN klep, voor de eerste klep.
MAIN_WACHTTIJD = 1

# Hoeveel seconden een klep aan staat.
KLEP_AAN_TIJD = 10

# Hoeveel seconden wachten na het uitzetten van een klep, voor de volgende.
KLEP_UIT_TIJD = 3


# =============================================================================
#  TEST "druk": DRUKMETER UITLEZEN VIA DE ANALOGE MODULE (RevPi AIO)
# =============================================================================
#
# Drukmeter: Festo SPTE (571485), 0...1 MPa (= 0...10 bar), voeding 18...30 V DC.
# Het analoge signaal gaat naar een spanningsingang van de AIO.
# Zet in piCtory bij de AIO het bereik van die ingang (Input1Range) op 0-10 V.
#
# Verloop van de test:
#   1. Verbinden. (Als DRUK_MAIN_KLEP_OPEN = True: MAIN klep open, lucht erop.)
#   2. Elke MEET_INTERVAL s de gemeten druk printen, MEET_DUUR s lang.
#   3. Stoppen: na MEET_DUUR, of met Ctrl+C / PLC-programma stoppen.

# Analoge ingang van de drukmeter.                CONTROLEER: bedrading
MEET_INGANG = "InputValue_1"

# Meetbereik: welke spanning (mV) hoort bij 0 bar en bij MAX_DRUK_BAR.
# CONTROLEER op het typeplaatje / de datasheet van de SPTE (standaard 0-10 V = 0-10 bar).
MAX_DRUK_BAR = 10.0
MEET_MV_BIJ_0_BAR = 0
MEET_MV_BIJ_MAX = 10000

# Om de hoeveel seconden de druk geprint wordt.
MEET_INTERVAL = 1

# Hoe lang meten (s). None = doorgaan tot Ctrl+C of het PLC-programma gestopt wordt.
MEET_DUUR = 60

# MAIN klep (MAIN_KLEP_UITGANG) aan het begin openzetten? Hij wordt nooit dichtgezet.
DRUK_MAIN_KLEP_OPEN = True
