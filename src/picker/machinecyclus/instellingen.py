"""
INSTELLINGEN VOOR DE MACHINECYCLUS

Alle getallen die je voor de machinecyclus normaal aanpast staan hier,
gesorteerd per onderdeel. Tijden in seconden, posities in mm.
Na het aanpassen: opslaan en het programma opnieuw starten.

Niet hier:
  - welk recept geladen wordt, cyclustijd, vision-timeout -> config/machine.toml
  - welke klem bij welk signaal hoort                     -> config/io_map.toml
  - het recept zelf (onderdelen, aantallen, bak, N)        -> config/recipes/<naam>.json
"""

# =============================================================================
#  ASSEN (X/Y-portaal)
# =============================================================================

# Max. tijd om alle assen naar de homepositie te brengen, daarna fout.
HOME_TIMEOUT = 30

# Max. tijd voor één beweging van de assen, daarna fout.
BEWEGING_TIMEOUT = 10

# Positie van elke bak: bak-nummer (veld "bin" in het recept / bak op de HMI) -> (x, y).
# CONTROLEER: meten op de machine. Dit zijn verzonnen getallen.
BAK_POSITIES = {
    1: (100.0, 300.0),
    2: (200.0, 300.0),
    3: (300.0, 300.0),
    4: (400.0, 300.0),
    5: (100.0, 450.0),
    6: (200.0, 450.0),
    7: (300.0, 450.0),
    8: (400.0, 450.0),
}

# Positie boven de trilplaat waar de grijper de onderdelen loslaat.
TRILPLAAT_POSITIE = (400.0, 100.0)


# =============================================================================
#  GRIJPER (pneumatische Z-as + elektromagneet)
# =============================================================================

# Max. tijd voor de Z-as om omlaag of omhoog te gaan, daarna fout.
Z_TIMEOUT = 3

# Zo lang staat de magneet onderin aan voordat de grijper omhoog gaat.
GRIJP_TIJD = 0.5

# Zo lang wachten na het uitzetten van de magneet, zodat alles eraf valt.
LOSLAAT_TIJD = 0.5


# =============================================================================
#  TRILPLAAT
# =============================================================================

# Zo lang trilt de plaat om de onderdelen te verspreiden ("trilduur").
# Geldt als de HMI voor de bak geen triltijd geeft (0).
TRILDUUR = 2.0

# Zo lang blijft de plaat gekanteld, zodat alles in de sealmachine valt.
# Geldt als de monteur op de HMI geen "tijd van kiepen trilplaat" invult (0).
KANTEL_TIJD = 1.5

# Max. tijd om weer vlak te komen na het kantelen, daarna fout.
KANTEL_TIMEOUT = 5


# =============================================================================
#  VISION
# =============================================================================

# Zo vaak mag het aantal fout zijn voor één onderdeel. Daarna fout (en stop),
# anders blijft de machine eindeloos opnieuw pakken.
MAX_POGINGEN = 5


# =============================================================================
#  SEALER
# =============================================================================

# Zo lang staat de sealer aan om het zakje dicht te maken.
# Geldt als de monteur op de HMI geen "tijd van zakje dichtdrukken" invult (0).
SEAL_TIJD = 2.0


# =============================================================================
#  STAPPENMOTOREN X EN Y (zelfde bedrading als de steppertest, picker/stepper)
# =============================================================================

# Snelheid bij handmatig verplaatsen op 100 %, in pulsen per seconde.
# De monteur kiest op de HMI een percentage ("snelheid van x-as / y-as").
# Maximum = 1000 / (2 x cycletime_ms uit machine.toml): bij 10 ms is dat 50.
JOG_SNELHEID = 50

# Percentage als de HMI 0 geeft (niet ingevuld).
JOG_STANDAARD_PROCENT = 50

# Snelheid bij het homen (naar de eindschakelaar), in pulsen per seconde.
HOME_SNELHEID = 25

# Gaat de as bij "heen" de verkeerde kant op? Zet dan op False.
X_HEEN_IS_DIR_AAN = True
Y_HEEN_IS_DIR_AAN = True

# Zelfde als DRIVER_AAN_ALS_ENABLE_AAN in picker/stepper/instellingen.py.
# False: de driver staat AAN als de ENABLE-uitgang UIT is (zo is de CL57Y getest).
DRIVER_AAN_ALS_ENABLE_AAN = False
