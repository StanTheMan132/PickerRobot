"""
INSTELLINGEN VOOR DE LAMP-TEST (ROOD / GEEL / GROEN)

Dit is het enige bestand dat je normaal hoeft aan te passen.
Na het aanpassen: opslaan en start_lamp.py opnieuw starten.

De lamp heeft drie kleuren, elk op een eigen uitgang van de DIO.
Een uitgang AAN = die kleur brandt.
"""

# Welke test start start_lamp.py?
#   "na-elkaar"  -> rood, geel, groen om de beurt aan              (zie TEST 1)
#   "knipperen"  -> de KLEUREN tegelijk aan en uit knipperen       (zie TEST 2)
#   "alles-aan"  -> alle drie de kleuren tegelijk aan              (zie TEST 3)
WELKE_TEST = "na-elkaar"  # "na-elkaar" / "knipperen" / "alles-aan"

# Klem per kleur. CONTROLEER: klopt dit met de bedrading?
ROOD = "O_10"
GEEL = "O_9"
GROEN = "O_8"

# Hoe vaak de hele test herhaald wordt. 1 = één keer.
HERHALINGEN = 5


# =============================================================================
#  TEST 1: NA ELKAAR   (WELKE_TEST = "na-elkaar")
# =============================================================================
#
# Elke kleur uit KLEUREN brandt AAN_TIJD s, daarna UIT_TIJD s alles uit,
# dan de volgende kleur. Zo zie je of elke kleur op de goede klem zit.

# Welke kleuren, in deze volgorde: "rood", "geel", "groen".
KLEUREN = ["rood", "geel", "groen"]

# Hoeveel seconden een kleur aan staat.
AAN_TIJD = 1

# Hoeveel seconden alles uit staat tussen twee kleuren.
UIT_TIJD = 0.2


# =============================================================================
#  TEST 2: KNIPPEREN   (WELKE_TEST = "knipperen")
# =============================================================================
#
# De kleuren uit KLEUREN gaan KNIPPER_KEER keer tegelijk aan en uit.

KNIPPER_KEER = 10
KNIPPER_AAN = 0.5  # s
KNIPPER_UIT = 0.5  # s


# =============================================================================
#  TEST 3: ALLES AAN   (WELKE_TEST = "alles-aan")
# =============================================================================
#
# Alle drie de kleuren ALLES_AAN_TIJD s tegelijk aan (HERHALINGEN telt hier niet).

ALLES_AAN_TIJD = 5
