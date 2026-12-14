"""
INSTELLINGEN VOOR DE HMI-KOPPELING (MODBUS TCP)

Of de HMI aan staat, en op welke poort: config/machine.toml, blok [hmi].
De registerlijst zelf: registers.py.
"""

# Registernummer in het document min dit getal = adres op de kabel.
#   1 -> register "1" is adres 0 (gebruikelijk: Modicon 00001 = adres 0)
#   0 -> register "1" is adres 1
# CONTROLEER: wat verwacht het HMI-programma? Klopt alles 1 register verschoven, pas dit aan.
ADRES_OFFSET = 1

# Unit-id (slave-id) waar de RevPi op antwoordt. None = op elke unit-id.
UNIT_ID = None

# Grootte van elke tabel: hoogste registernummer + 1.
TABEL_GROOTTE = 200

# Eenheid van de tijden die de HMI stuurt (triltijd, tijd kiepen, tijd dichtdrukken, ...).
# 0.1 -> de HMI stuurt tienden van seconden (25 = 2,5 s).
# CONTROLEER: welke eenheid gebruikt het HMI-programma?
TIJD_EENHEID_S = 0.1
