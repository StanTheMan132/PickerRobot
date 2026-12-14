"""HMI via Modbus TCP: registerlijst, server, recept van de HMI en status naar de HMI."""

import socket
import struct

import pytest
from conftest import io
from test_machinecyclus import DT, plant

from picker.__main__ import _ExpectedCounts
from picker.cycle import Cycle
from picker.hmi import Registerbank
from picker.hmi import instellingen as hmi_ins
from picker.hmi.koppeling import lees_recept, schrijf_status
from picker.hmi.modbus_server import bits_naar_bytes, bytes_naar_bits, start_server, verwerk_pdu
from picker.hmi.registers import COILS, HOLDING, PULS, TABELLEN
from picker.machinecyclus import build_machinecyclus


# =============================================================================
#  REGISTERLIJST
# =============================================================================

@pytest.mark.parametrize("tabel", TABELLEN)
def test_geen_dubbele_adressen(tabel):
    adressen = list(TABELLEN[tabel].values())
    assert len(adressen) == len(set(adressen))
    assert all(1 <= a < hmi_ins.TABEL_GROOTTE for a in adressen)


def test_puls_commandos_bestaan():
    assert PULS <= COILS.keys()


def test_adressen_uit_het_document():
    assert COILS["vulproces_starten"] == 1
    assert HOLDING["aantal_bak_8"] == 8
    assert HOLDING["grijpertype_bak_1"] == 21
    assert HOLDING["triltijd_bak_8"] == 68
    assert HOLDING["aantal_zakjes"] == 82
    assert HOLDING["wisselplaats_ballon"] == 133


# =============================================================================
#  MODBUS
# =============================================================================

def test_bits_inpakken_en_uitpakken():
    bits = [True, False, True, True, False, False, False, False, True]
    assert bits_naar_bytes(bits) == bytes([0b00001101, 0b00000001])
    assert bytes_naar_bits(bits_naar_bytes(bits), len(bits)) == bits


def test_schrijf_coil_met_offset():
    bank = Registerbank()
    # adres 0 op de kabel = register 1 = vulproces_starten
    antwoord = verwerk_pdu(bank, struct.pack(">BHH", 5, 0, 0xFF00), offset=1)
    assert antwoord == struct.pack(">BHH", 5, 0, 0xFF00)
    assert bank.coil("vulproces_starten")


def test_schrijf_en_lees_holding_registers():
    bank = Registerbank()
    pdu = struct.pack(">BHHB3H", 16, 0, 3, 6, 4, 0, 7)  # aantal bak 1..3
    assert verwerk_pdu(bank, pdu, offset=1) == struct.pack(">BHH", 16, 0, 3)
    assert bank.holding("aantal_bak_1") == 4 and bank.holding("aantal_bak_3") == 7
    assert verwerk_pdu(bank, struct.pack(">BHH", 3, 0, 3), offset=1) == struct.pack(">BB3H", 3, 6, 4, 0, 7)


def test_lees_status_bits():
    bank = Registerbank()
    bank.zet_discrete("noodstop_ingedrukt", True)  # register 12
    antwoord = verwerk_pdu(bank, struct.pack(">BHH", 2, 11, 1), offset=1)
    assert antwoord == bytes([2, 1, 1])


def test_fouten():
    bank = Registerbank()
    assert verwerk_pdu(bank, bytes([7])) == bytes([0x87, 1])  # onbekende functie
    assert verwerk_pdu(bank, struct.pack(">BHH", 3, 5000, 1)) == bytes([0x83, 2])  # adres bestaat niet
    assert verwerk_pdu(bank, struct.pack(">BHH", 5, 0, 0x1234)) == bytes([0x85, 3])  # ongeldige waarde


def test_server_via_netwerk():
    bank = Registerbank()
    server = start_server(bank, "127.0.0.1", 0)
    try:
        port = server.server_address[1]
        with socket.create_connection(("127.0.0.1", port), timeout=2) as s:
            pdu = struct.pack(">BHH", 6, HOLDING["aantal_zakjes"] - hmi_ins.ADRES_OFFSET, 3)
            s.sendall(struct.pack(">HHHB", 42, 0, len(pdu) + 1, 1) + pdu)
            antwoord = s.recv(64)
        assert antwoord == struct.pack(">HHHB", 42, 0, len(pdu) + 1, 1) + pdu
        assert bank.holding("aantal_zakjes") == 3
    finally:
        server.shutdown()
        server.server_close()


# =============================================================================
#  RECEPT VAN DE HMI
# =============================================================================

def vul_recept(bank, aantallen=None, zakjes=2, lengte=150):
    for bak, aantal in (aantallen or {1: 4, 3: 6}).items():
        bank.zet_holding(f"aantal_bak_{bak}", aantal)
    bank.zet_holding("aantal_zakjes", zakjes)
    bank.zet_holding("lengte_zakje", lengte)


def test_recept_van_hmi():
    bank = Registerbank()
    vul_recept(bank)
    bank.zet_holding("triltijd_bak_3", 25)
    bank.zet_holding("magneetkracht_bak_1", 60)
    r = lees_recept(bank)
    assert [(it.bin, it.count) for it in r.items] == [(1, 4), (3, 6)]
    assert r.bags == 2 and r.bag_length_mm == 150
    assert r.items[0].magnet_percent == 60 and r.items[0].vibrate_s is None
    assert r.items[1].magnet_percent == 100 and r.items[1].vibrate_s == pytest.approx(2.5)
    assert bank.input("fout_aantal_zakjes") == 0 and bank.input("fout_lengte_zakje") == 0


@pytest.mark.parametrize("kwargs, fout", [
    ({"zakjes": 0}, "fout_aantal_zakjes"),
    ({"lengte": 0}, "fout_lengte_zakje"),
    ({"aantallen": {1: 0}}, None),
    ({"aantallen": {1: 99}}, None),
])
def test_ongeldig_recept_van_hmi(kwargs, fout):
    bank = Registerbank()
    vul_recept(bank, **kwargs)
    assert lees_recept(bank) is None
    if fout:
        assert bank.input(fout) == 1


# =============================================================================
#  MACHINE BEDIENEN VIA DE HMI
# =============================================================================

@pytest.fixture
def hmi_run(ctx, backend, clock, vision):
    ctx.hmi = bank = Registerbank()
    vision.count_for = _ExpectedCounts(ctx)
    backend.set_input(io("estop_ok"), True)
    sm = build_machinecyclus(clock)
    cyc = Cycle(ctx, [sm])
    seen = []

    def step(n=1):
        for _ in range(n):
            plant(backend)
            cyc.step()
            clock.now += DT
            if not seen or seen[-1] != sm.current.name:
                seen.append(sm.current.name)

    def until(state, max_s=120):
        for _ in range(int(max_s / DT)):
            if sm.current.name == state:
                return
            step()
        raise AssertionError(f"{state} niet bereikt, nu in {sm.current.name}")

    return sm, bank, step, until, seen


def test_vulproces_via_hmi(hmi_run, ctx):
    sm, bank, step, until, seen = hmi_run
    until("IDLE")
    step()
    assert bank.discrete("basisstand") and not bank.discrete("vulprogramma_bezig")
    vul_recept(bank)
    bank.zet_coil("vulproces_starten", True)
    step(2)
    assert not bank.coil("vulproces_starten")  # puls teruggezet
    assert seen[-3:] == ["IDLE", "RECEPT_INVOEREN", "NAAR_ONDERDEEL"]
    assert bank.discrete("vulprogramma_bezig")
    assert bank.input("zakjes_te_gaan") == 2
    until("ORDER_BIJWERKEN")
    step()
    assert bank.input("zakjes_te_gaan") == 1
    until("IDLE")
    assert seen.count("ZAKJE_SEALEN") == 2
    assert seen.count("VISION_TELLEN") == 4  # 2 bakken x 2 zakjes


def test_stoppen_na_zakje(hmi_run):
    sm, bank, step, until, seen = hmi_run
    until("IDLE")
    vul_recept(bank, zakjes=5)
    bank.zet_coil("vulproces_starten", True)
    until("TRILPLAAT_TRILLEN")
    bank.zet_coil("vulproces_stoppen", True)
    until("IDLE")
    assert seen.count("ZAKJE_SEALEN") == 1  # zakje wel afgemaakt
    assert "GESTOPT" not in seen


def test_pauzeren_na_zakje(hmi_run):
    sm, bank, step, until, seen = hmi_run
    until("IDLE")
    vul_recept(bank, zakjes=2)
    bank.zet_coil("vulproces_starten", True)
    until("TRILPLAAT_TRILLEN")
    bank.zet_coil("vulproces_pauzeren", True)
    until("ORDER_BIJWERKEN")
    step(40)
    assert sm.current.name == "ORDER_BIJWERKEN"  # wacht
    bank.zet_coil("vulproces_starten", True)
    until("IDLE")
    assert seen.count("ZAKJE_SEALEN") == 2


def test_ongeldig_hmi_recept_blijft_in_recept_invoeren(hmi_run):
    sm, bank, step, until, seen = hmi_run
    until("IDLE")
    vul_recept(bank, zakjes=0)
    bank.zet_coil("vulproces_starten", True)
    step(5)
    assert sm.current.name == "RECEPT_INVOEREN"
    assert bank.input("fout_aantal_zakjes") == 1
    bank.zet_holding("aantal_zakjes", 1)
    bank.zet_coil("vulproces_starten", True)
    step(2)
    assert seen[-3:-1] == ["RECEPT_INVOEREN", "NAAR_ONDERDEEL"]
    assert bank.input("fout_aantal_zakjes") == 0


def test_noodstop_error_en_reset_via_hmi(hmi_run, ctx, backend):
    sm, bank, step, until, seen = hmi_run
    until("IDLE")
    backend.set_input(io("estop_ok"), False)
    step()
    assert sm.current.name == "GESTOPT"
    assert bank.discrete("noodstop_ingedrukt")
    backend.set_input(io("estop_ok"), True)
    ctx.raise_fault("TEST", "test")
    step()
    assert bank.discrete("error_aanwezig")
    bank.zet_coil("reset", True)
    step(2)
    assert ctx.fault is None and not bank.discrete("error_aanwezig")
    until("IDLE")


def test_tijd_bezig(ctx):
    ctx.hmi = bank = Registerbank()
    ctx.cyclus.start_tijd = 0.0
    schrijf_status(ctx, "VISION_TELLEN", nu=(2 * 60 + 5) * 60 + 30)
    assert bank.input("tijd_bezig_uren") == 2 and bank.input("tijd_bezig_minuten") == 5
    schrijf_status(ctx, "IDLE", nu=10_000)
    assert bank.input("tijd_bezig_uren") == 0 and bank.input("tijd_bezig_minuten") == 0
