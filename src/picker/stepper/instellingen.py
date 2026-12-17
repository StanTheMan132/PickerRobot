"""
INSTELLINGEN VOOR DE STAPPENMOTOR-TEST

Dit is het enige bestand dat je normaal hoeft aan te passen.
Na het aanpassen: opslaan en het testscript opnieuw starten.
"""

# =============================================================================
#  WELKE TEST
#  Geldt voor zowel  python3 -m picker.stepper  als  start_stepper.py
# =============================================================================

# "positie"        = van startpositie (0 mm) langs de POSITIES en terug  (zie TEST 2)
# "heen-en-terug"  = rondjes of pulsen heen, wachten, terug             (zie TEST 1)
# "trilmotor"      = trilmotor een paar keer aan en uit                  (zie TEST 3)
WELKE_TEST = "heen-en-terug"  # "positie" / "heen-en-terug" / "trilmotor"


# =============================================================================
#  TEST 3: TRILMOTOR AAN / UIT   (WELKE_TEST = "trilmotor")
# =============================================================================

# Verloop van de test:
#   1. Trilmotor TRIL_AAN_TIJD seconden AAN
#   2. Trilmotor TRIL_UIT_TIJD seconden UIT
#   3. Stap 1 en 2 herhalen, in totaal TRIL_HERHALINGEN keer
#   4. Trilmotor uit (gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop)
# De stappenmotor doet bij deze test niets.

# Klem waar de trilmotor (of zijn relais) op zit.
TRIL_UITGANG = "O_3"

# Hoeveel seconden de trilmotor per keer aan staat.
TRIL_AAN_TIJD = 1

# Hoeveel seconden de trilmotor uit staat tussen twee keer aan.
TRIL_UIT_TIJD = 2

# Hoe vaak aan en uit. 1 = één keer aan en weer uit.
TRIL_HERHALINGEN = 1

# Gaat de trilmotor juist AAN als de uitgang UIT staat? Zet dan op False.
TRIL_AAN_ALS_UITGANG_AAN = True


# =============================================================================
#  TEST 2: LANGS POSITIES EN TERUG NAAR START   (WELKE_TEST = "positie")
# =============================================================================

# Verloop van de test:
#   1. De plek waar de motor staat bij het starten = startpositie = 0 mm
#   2. Naar elke positie in POSITIES, in volgorde van boven naar beneden.
#      Op elke positie WACHTTIJD_OP_POSITIE seconden stilstaan.
#   3. Terug naar de startpositie (0 mm)
#   4. Positie vasthouden tot je op Enter drukt, dan gaat de driver uit

# Hoeveel pulsen 1 millimeter is. Klopt de afstand niet precies? Pas dit aan.
# Voorbeeld: de motor gaat 95 mm in plaats van 100 mm -> 3 x 100 / 95 = 3.16
PULSEN_PER_MM = 3

# De posities, in millimeters VANAF DE STARTPOSITIE (niet vanaf de vorige positie).
# Positief = links van de start, negatief = rechts van de start.
# Elke regel: ("naam", millimeters),   <- vergeet de komma aan het eind niet
# Een positie toevoegen of weghalen = een regel toevoegen of weghalen.
POSITIES = [
    ("A", 500),
    ("B", 800),
    ("C", 50),
    ("D", 10),
]

# Hoeveel seconden de motor op elke positie stilstaat voordat hij verder gaat.
WACHTTIJD_OP_POSITIE = 2


# =============================================================================
#  TEST 1: HEEN EN TERUG   (WELKE_TEST = "heen-en-terug")
# =============================================================================

# Verloop van de test:
#   1. HEEN_RONDJES (of HEEN_PULSEN) draaien in de richting HEEN_RICHTING
#   2. WACHTTIJD seconden stilstaan (driver blijft aan en houdt de positie vast)
#   3. TERUG_RONDJES (of TERUG_PULSEN) draaien de andere kant op
#   4. Positie vasthouden tot je op Enter drukt, dan gaat de driver uit
#
# Rondjes mogen een kommagetal zijn, met een PUNT: 0.5 = half rondje, 2.25 = 2¼ rondje.

# Welke kant de motor eerst op draait: "links" of "rechts".
HEEN_RICHTING = "links"

# Hoeveel rondjes heen.
HEEN_RONDJES = 6

# Hoeveel seconden de motor stilstaat voordat hij terugdraait.
WACHTTIJD = 3

# Hoeveel rondjes terug (de andere kant op).
# "= HEEN_RONDJES" betekent: precies even ver terug, dus terug naar het startpunt.
# Wil je een ander aantal? Vervang het door een getal, bijv. TERUG_RONDJES = 0.5
# Wil je niet terugdraaien? Zet het op 0.
TERUG_RONDJES = HEEN_RONDJES


# -----------------------------------------------------------------------------
#  OF: AANTAL PULSEN IN PLAATS VAN RONDJES
#
#  None  = niet gebruikt; dan gelden HEEN_RONDJES / TERUG_RONDJES hierboven.
#  Getal = precies zoveel pulsen; de rondjes hierboven tellen dan NIET meer mee.
#          Moet een heel getal zijn, bijv. HEEN_PULSEN = 37
# -----------------------------------------------------------------------------

# Hoeveel pulsen heen.
HEEN_PULSEN = None  

# Hoeveel pulsen terug.
# "= HEEN_PULSEN" betekent: precies even ver terug. Wil je een ander aantal?
# Vervang het door een getal. Niet terugdraaien? Zet het op 0.
TERUG_PULSEN = HEEN_PULSEN


# =============================================================================
#  MOTOR
# =============================================================================

# Hoeveel pulsen de motor nodig heeft voor 1 volledig rondje.
# Dit hangt af van de DIP-switches op de CL57Y. Andere DIP-stand = dit getal aanpassen.
PULSEN_PER_RONDJE = 400

# Hoe snel de motor draait, in pulsen per seconde.
# Maximum = 1000 / (2 x PULS_LENGTE_MS). Met PULS_LENGTE_MS = 20 is dat 25.
# Voorbeeld: 20 pulsen/s bij 400 pulsen per rondje = 1 rondje in 20 seconden.
SNELHEID = 67

# Hoe lang één puls aan blijft (en daarna minstens even lang uit), in milliseconden.
# De RevPi stuurt zijn uitgangen maar eens per "buscyclus" naar de klemmen.
# Een kortere puls dan dat komt NOOIT bij de driver aan: de motor staat dan stil.
# Het script meet de buscyclus bij het starten en waarschuwt als dit te kort is.
PULS_LENGTE_MS = 8


# Hoe lang het script wacht na het omzetten van de richting (DIR), voordat de
# eerste puls komt, in milliseconden. De nieuwe richting moet eerst echt op de
# klem staan; anders gaan de eerste pulsen nog de OUDE kant op. Bij kleine
# bewegingen draait de motor dan alleen maar één kant op.
RICHTING_WACHTTIJD_MS = 20

# Hoe lang het script wacht na het AANZETTEN van de driver, voordat de eerste
# beweging begint, in seconden. Een closed-loop driver (CL57Y) moet eerst
# opstarten; pulsen in die tijd worden genegeerd. Is de EERSTE beweging te kort
# en de tweede wel goed? Maak dit dan groter.
DRIVER_OPSTART_WACHTTIJD = 1.0


# =============================================================================
#  AANSLUITINGEN OP DE REVPI
#  De naam moet overeenkomen met de klem waar de draad echt op zit.
# =============================================================================

STEP_UITGANG = "O_12"    # draad naar PUL op de CL57Y (elke puls = 1 stap)
DIR_UITGANG = "O_13"     # draad naar DIR op de CL57Y (draairichting)
ENABLE_UITGANG = "O_14"  # draad naar ENA op de CL57Y (driver aan/uit). None = niet aangesloten

# Draad van ALM (alarm) op de CL57Y naar een ingang, bijv. "I_9".
# None = niet aangesloten; de test let dan niet op alarmen.
ALARM_INGANG = None

# Optioneel: een eindschakelaar die de beweging stopt, bijv. "I_5". None = geen.
STOP_INGANG = None


# =============================================================================
#  OMDRAAIEN (alleen aanpassen als iets verkeerd om werkt)
# =============================================================================

# Draait de motor bij "links" naar rechts? Zet dan op False.
LINKS_IS_DIR_AAN = True

# Staat de driver UIT als ENABLE aan is (en andersom)? Zet dan op False.
DRIVER_AAN_ALS_ENABLE_AAN = False

# Meldt de test meteen "alarm" terwijl er niets mis is? Zet dan op False.
ALARM_ALS_INGANG_AAN = True
