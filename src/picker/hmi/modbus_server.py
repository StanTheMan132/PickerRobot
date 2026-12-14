"""Kleine Modbus TCP-server: de HMI (client) leest en schrijft de Registerbank.

Draait in een eigen thread naast de PLC-cyclus, zodat de cyclus nooit op het
netwerk wacht. Ondersteunt de functiecodes die een HMI gebruikt:

    01 lees coils             05 schrijf 1 coil       15 schrijf meerdere coils
    02 lees discrete inputs   06 schrijf 1 register   16 schrijf meerdere registers
    03 lees holding registers
    04 lees input registers

Een Modbus TCP-bericht = MBAP-kop (7 bytes) + PDU (functiecode + data).
"""

from __future__ import annotations

import logging
import socketserver
import struct
import threading

from . import instellingen as ins
from .geheugen import Registerbank

log = logging.getLogger("picker.hmi.modbus")

# Foutcodes (exception codes) van Modbus
ONBEKENDE_FUNCTIE = 1
ONGELDIG_ADRES = 2
ONGELDIGE_WAARDE = 3

LEES = {1: "coils", 2: "discrete", 3: "holding", 4: "input"}
MAX_BITS = 2000
MAX_WOORDEN = 125


# =============================================================================
#  EEN VERZOEK VERWERKEN (los van het netwerk, zodat het te testen is)
# =============================================================================

def verwerk_pdu(bank: Registerbank, pdu: bytes, offset: int = ins.ADRES_OFFSET) -> bytes:
    """Verwerk één PDU en geef het antwoord-PDU terug."""
    if not pdu:
        return fout_antwoord(0, ONBEKENDE_FUNCTIE)
    fc = pdu[0]
    try:
        if fc in LEES:
            return lees_verzoek(bank, fc, pdu, offset)
        if fc == 5:
            return schrijf_coil(bank, pdu, offset)
        if fc == 6:
            return schrijf_register(bank, pdu, offset)
        if fc == 15:
            return schrijf_coils(bank, pdu, offset)
        if fc == 16:
            return schrijf_registers(bank, pdu, offset)
        return fout_antwoord(fc, ONBEKENDE_FUNCTIE)
    except IndexError:
        return fout_antwoord(fc, ONGELDIG_ADRES)
    except (ValueError, struct.error):
        return fout_antwoord(fc, ONGELDIGE_WAARDE)


def fout_antwoord(fc: int, code: int) -> bytes:
    return bytes([fc | 0x80, code])


def lees_verzoek(bank, fc, pdu, offset) -> bytes:
    adres, aantal = struct.unpack(">HH", pdu[1:5])
    tabel = LEES[fc]
    bits = tabel in ("coils", "discrete")
    if not 1 <= aantal <= (MAX_BITS if bits else MAX_WOORDEN):
        raise ValueError(aantal)
    waarden = bank.lees(tabel, adres + offset, aantal)
    data = bits_naar_bytes(waarden) if bits else struct.pack(f">{aantal}H", *waarden)
    return bytes([fc, len(data)]) + data


def schrijf_coil(bank, pdu, offset) -> bytes:
    adres, waarde = struct.unpack(">HH", pdu[1:5])
    if waarde not in (0x0000, 0xFF00):
        raise ValueError(waarde)
    bank.schrijf("coils", adres + offset, [waarde == 0xFF00])
    return pdu[:5]  # antwoord = verzoek


def schrijf_register(bank, pdu, offset) -> bytes:
    adres, waarde = struct.unpack(">HH", pdu[1:5])
    bank.schrijf("holding", adres + offset, [waarde])
    return pdu[:5]


def schrijf_coils(bank, pdu, offset) -> bytes:
    adres, aantal, n_bytes = struct.unpack(">HHB", pdu[1:6])
    if not 1 <= aantal <= MAX_BITS or n_bytes != (aantal + 7) // 8 or len(pdu) < 6 + n_bytes:
        raise ValueError(aantal)
    bank.schrijf("coils", adres + offset, bytes_naar_bits(pdu[6:6 + n_bytes], aantal))
    return pdu[:5]


def schrijf_registers(bank, pdu, offset) -> bytes:
    adres, aantal, n_bytes = struct.unpack(">HHB", pdu[1:6])
    if not 1 <= aantal <= MAX_WOORDEN or n_bytes != 2 * aantal or len(pdu) < 6 + n_bytes:
        raise ValueError(aantal)
    bank.schrijf("holding", adres + offset, list(struct.unpack(f">{aantal}H", pdu[6:6 + n_bytes])))
    return pdu[:5]


def bits_naar_bytes(bits: list[bool]) -> bytes:
    """Modbus: bit 0 van byte 0 = eerste coil."""
    out = bytearray((len(bits) + 7) // 8)
    for i, b in enumerate(bits):
        if b:
            out[i // 8] |= 1 << (i % 8)
    return bytes(out)


def bytes_naar_bits(data: bytes, aantal: int) -> list[bool]:
    return [bool(data[i // 8] >> (i % 8) & 1) for i in range(aantal)]


# =============================================================================
#  NETWERK
# =============================================================================

def lees_precies(sock, n: int) -> bytes | None:
    data = b""
    while len(data) < n:
        stuk = sock.recv(n - len(data))
        if not stuk:
            return None  # verbinding dicht
        data += stuk
    return data


class _Verbinding(socketserver.BaseRequestHandler):
    """Eén HMI-verbinding: verzoeken beantwoorden tot de HMI ophangt."""

    def handle(self) -> None:
        bank = self.server.bank
        log.info("HMI verbonden vanaf %s", self.client_address[0])
        while True:
            kop = lees_precies(self.request, 7)
            if kop is None:
                break
            transactie, protocol, lengte, unit = struct.unpack(">HHHB", kop)
            pdu = lees_precies(self.request, lengte - 1) if lengte > 1 else b""
            if pdu is None:
                break
            if protocol != 0 or (ins.UNIT_ID is not None and unit != ins.UNIT_ID):
                continue  # niet voor ons: niet antwoorden
            antwoord = verwerk_pdu(bank, pdu)
            self.request.sendall(struct.pack(">HHHB", transactie, 0, len(antwoord) + 1, unit) + antwoord)
        log.info("HMI-verbinding gesloten (%s)", self.client_address[0])


class _Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True


def start_server(bank: Registerbank, host: str = "0.0.0.0", port: int = 502) -> _Server:
    """Start de server in een achtergrond-thread. Stoppen: server.shutdown()."""
    server = _Server((host, port), _Verbinding)
    server.bank = bank
    threading.Thread(target=server.serve_forever, name="modbus-hmi", daemon=True).start()
    log.info("Modbus TCP-server voor de HMI op %s:%d", host, server.server_address[1])
    return server
