"""Het registergeheugen dat de HMI (via Modbus) en de PLC-cyclus delen.

De Modbus-server draait in een eigen thread; daarom gaat alles via één lock.
Index in een tabel = registernummer uit registers.py (index 0 wordt niet gebruikt).
"""

from __future__ import annotations

import threading

from . import instellingen as ins
from .registers import COILS, DISCRETE, HOLDING, INPUT

MAX_WAARDE = 0xFFFF


class Registerbank:
    def __init__(self, grootte: int = ins.TABEL_GROOTTE) -> None:
        self._lock = threading.Lock()
        self.tabellen: dict[str, list] = {
            "coils": [False] * grootte,
            "discrete": [False] * grootte,
            "holding": [0] * grootte,
            "input": [0] * grootte,
        }

    # --- PLC-kant: op naam ----------------------------------------------------

    def coil(self, naam: str) -> bool:
        with self._lock:
            return self.tabellen["coils"][COILS[naam]]

    def neem_puls(self, naam: str) -> bool:
        """Lees een puls-commando en zet het meteen terug op 0. True = de HMI gaf het commando."""
        with self._lock:
            nr = COILS[naam]
            waarde = self.tabellen["coils"][nr]
            self.tabellen["coils"][nr] = False
            return waarde

    def holding(self, naam: str) -> int:
        with self._lock:
            return self.tabellen["holding"][HOLDING[naam]]

    def zet_discrete(self, naam: str, waarde: bool) -> None:
        with self._lock:
            self.tabellen["discrete"][DISCRETE[naam]] = bool(waarde)

    def zet_input(self, naam: str, waarde: int) -> None:
        with self._lock:
            self.tabellen["input"][INPUT[naam]] = max(0, min(MAX_WAARDE, int(waarde)))

    # --- Modbus-kant: op registernummer ----------------------------------------

    def lees(self, tabel: str, start: int, aantal: int) -> list:
        """Raises IndexError als (een deel van) het bereik niet bestaat."""
        with self._lock:
            t = self.tabellen[tabel]
            if start < 1 or start + aantal > len(t):
                raise IndexError(start)
            return t[start:start + aantal]

    def schrijf(self, tabel: str, start: int, waarden: list) -> None:
        with self._lock:
            t = self.tabellen[tabel]
            if start < 1 or start + len(waarden) > len(t):
                raise IndexError(start)
            t[start:start + len(waarden)] = waarden

    # --- Voor de HMI-kant in tests en de simulatie ------------------------------

    def zet_coil(self, naam: str, waarde: bool) -> None:
        self.schrijf("coils", COILS[naam], [bool(waarde)])

    def zet_holding(self, naam: str, waarde: int) -> None:
        self.schrijf("holding", HOLDING[naam], [int(waarde)])

    def discrete(self, naam: str) -> bool:
        return self.lees("discrete", DISCRETE[naam], 1)[0]

    def input(self, naam: str) -> int:
        return self.lees("input", INPUT[naam], 1)[0]
