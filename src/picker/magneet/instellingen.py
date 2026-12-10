"""
INSTELLINGEN VOOR DE ELEKTROMAGNEET-TEST (PWM)

Dit is het enige bestand dat je normaal hoeft aan te passen.
Na het aanpassen: opslaan en start_magneet.py opnieuw starten.

HOE PWM DE STERKTE REGELT
-------------------------
De uitgang wordt heel snel aan en uit geschakeld (bijv. 400 keer per seconde).
Het percentage (duty cycle) is hoe lang hij per keer AAN staat:
    100 % = altijd aan  -> volle stroom  -> volle kracht
     50 % = half aan    -> ~halve stroom -> minder kracht
      0 % = uit
De spoel van de magneet "middelt" dit: hij ziet een lagere gemiddelde stroom.
Ruwe vuistregel: kracht ~ stroom x stroom, dus 50 % geeft ongeveer 25 % kracht.
Hoe het echt uitpakt verschilt per magneet: dat is precies wat deze test laat zien.

EERST IN PICTORY INSTELLEN (anders doet PWM niets)
--------------------------------------------------
Klik in piCtory op de RevPi DIO, tabblad "Memory":
  - OutputPWMActive:     zet het bit van de magneet-uitgang aan.
                         O_1 = 1, O_2 = 2, O_3 = 4, O_4 = 8, ...  (meerdere: optellen)
  - OutputPWMFrequency:  de PWM-frequentie. Voor een magneetspoel is een lage
                         frequentie meestal prima (bijv. 200-400 Hz).
Daarna: opslaan als startconfiguratie en "Reset driver".

HARDWARE: CONTROLEER
--------------------
  - Een DIO-uitgang kan max. 500 mA leveren. Trekt de magneet meer? Dan een
    MOSFET-module of SSR ertussen die PWM aankan (GEEN gewoon relais: dat kan
    niet honderden keren per seconde schakelen).
  - Over de magneetspoel moet een vrijloopdiode zitten.
"""

# Welke test start start_magneet.py?
#   "sterkte"    -> de magneet na elkaar op de STERKTES hieronder   (zie TEST 1)
#   "piek-houd"  -> eerst kort hard, dan zachter vasthouden          (zie TEST 2)
WELKE_TEST = "sterkte"  # "sterkte" of "piek-houd"

# Klem waar de magneet op zit. Bij O_1 hoort de PWM-waarde PWM_1, enz.
# CONTROLEER: klopt dit met de bedrading?
MAGNEET_UITGANG = "O_1"

# Hoeveel seconden de magneet UIT staat tussen twee stappen (voor beide tests).
# Gebruik deze tijd om een nieuw onderdeel / gewicht klaar te leggen.
UIT_TIJD = 3

# Hoe vaak de hele test herhaald wordt (voor beide tests). 1 = één keer.
HERHALINGEN = 1


# =============================================================================
#  TEST 1: STERKTE   (WELKE_TEST = "sterkte")
# =============================================================================
#
# Doel: kijken bij welke PWM-waarde de magneet een onderdeel nog oppakt / vasthoudt.
#
# Verloop van de test:
#   1. Magneet uit, aftellen.
#   2. Voor elke waarde in STERKTES: magneet AAN_TIJD s op die sterkte,
#      dan UIT_TIJD s uit. KIJK: pakt hij het onderdeel nog op? Valt het eraf?
#   3. Stap 2 HERHALINGEN keer.
#   4. Magneet uit (gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop).

# Sterktes in procent (0-100), in deze volgorde.
STERKTES = [100, 80, 60, 40, 30, 20]

# Hoeveel seconden de magneet per sterkte aan staat.
AAN_TIJD = 5


# =============================================================================
#  TEST 2: PIEK-HOUD   (WELKE_TEST = "piek-houd")
# =============================================================================
#
# Doel: met volle kracht oppakken, dan met minder stroom vasthouden.
# Minder stroom = de spoel wordt minder warm en laat sneller los.
#
# Verloop van de test:
#   1. Magneet uit, aftellen.
#   2. PIEK_STERKTE % gedurende PIEK_TIJD s   (oppakken)
#   3. HOUD_STERKTE % gedurende HOUD_TIJD s   (vasthouden)
#      KIJK: blijft het onderdeel hangen als de magneet terugschakelt?
#   4. Magneet UIT_TIJD s uit. Stap 2-4 HERHALINGEN keer.
#   5. Magneet uit (gebeurt ook altijd bij een fout, Ctrl+C of PLC-stop).

PIEK_STERKTE = 100   # %
PIEK_TIJD = 0.5      # s
HOUD_STERKTE = 40    # %
HOUD_TIJD = 5        # s
