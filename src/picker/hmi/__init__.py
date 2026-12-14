"""HMI (touchscreen) via Modbus TCP. De RevPi is de server, de HMI de client.

    registers.py      de registerlijst (adressen) uit "HMI-revpi modbus register"
    instellingen.py   adres-offset, unit-id, eenheid van tijden
    geheugen.py       Registerbank: het geheugen dat HMI en PLC-cyclus delen
    modbus_server.py  de Modbus TCP-server (eigen thread)
    koppeling.py      elke cyclus: commando's lezen, recept lezen, status schrijven
"""

from .geheugen import Registerbank

__all__ = ["Registerbank"]
