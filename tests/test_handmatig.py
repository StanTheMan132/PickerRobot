"""HANDMATIG: de machine bedienen met de knoppen van de HMI (0x 31-44)."""

import pytest
from conftest import io
from test_machinecyclus import DT, plant

from picker.cycle import Cycle
from picker.devices import Devices
from picker.hmi import Registerbank
from picker.machinecyclus import build_machinecyclus


@pytest.fixture
def hand(ctx, backend, clock):
    ctx.hmi = bank = Registerbank()
    ctx.devices = Devices.create(ctx.signals, clock=clock)
    backend.set_input(io("estop_ok"), True)
    sm = build_machinecyclus(clock)
    cyc = Cycle(ctx, [sm])
    endstop = {"x": True}

    def step(n=1):
        for _ in range(n):
            plant(backend)
            backend.set_input(io("endstop_x"), endstop["x"])
            cyc.step()
            clock.now += DT

    def until(state, max_s=30):
        for _ in range(int(max_s / DT)):
            if sm.current.name == state:
                return
            step()
        raise AssertionError(f"{state} niet bereikt, nu in {sm.current.name}")

    until("IDLE")
    endstop["x"] = False  # weg van de eindschakelaar na het homen
    return sm, bank, step, until, backend, ctx


def out(backend, name):
    return backend.read(io(name))


def test_knop_brengt_idle_naar_handmatig(hand):
    sm, bank, step, until, be, ctx = hand
    bank.zet_coil("trilplaat_aan", True)
    step(2)
    assert sm.current.name == "HANDMATIG"
    assert out(be, "vibrate")
    bank.zet_coil("trilplaat_aan", False)
    step()
    assert not out(be, "vibrate")


def test_x_as_heen_en_stoppen(hand):
    sm, bank, step, until, be, ctx = hand
    x = ctx.devices.gantry.x
    bank.zet_coil("x_heen", True)
    step(20)
    assert sm.current.name == "HANDMATIG"
    assert x.position > 5
    bank.zet_coil("x_heen", False)
    step()
    pos = x.position
    step(10)
    assert x.position == pos
    assert not out(be, "x_step")


def test_snelheid_van_de_hmi(hand):
    sm, bank, step, until, be, ctx = hand
    bank.zet_holding("snelheid_x", 100)
    bank.zet_coil("x_heen", True)
    step(2)
    assert ctx.devices.gantry.x._rate_hz == 50
    bank.zet_holding("snelheid_x", 20)
    step()
    assert ctx.devices.gantry.x._rate_hz == 10


def test_x_as_niet_als_z_beneden(hand):
    sm, bank, step, until, be, ctx = hand
    bank.zet_coil("z_heen", True)
    step(3)
    assert out(be, "valve_z") and out(be, "valve_main")
    bank.zet_coil("z_heen", False)
    bank.zet_coil("x_heen", True)
    step(10)
    assert ctx.devices.gantry.x.position == 0  # z is beneden: x beweegt niet
    assert out(be, "valve_z")  # z blijft beneden tot "terug"
    bank.zet_coil("z_terug", True)
    step(3)
    assert not out(be, "valve_z")
    assert ctx.devices.gantry.x.position > 0


def test_magneet_sealer_en_kantelen(hand):
    sm, bank, step, until, be, ctx = hand
    for k in ("magneet_aan", "sealer_sluiten", "trilplaat_op"):
        bank.zet_coil(k, True)
    step(2)
    assert out(be, "magnet") and out(be, "valve_seal") and out(be, "tilt")
    for k in ("magneet_aan", "sealer_sluiten", "trilplaat_op"):
        bank.zet_coil(k, False)
    step()
    assert not (out(be, "magnet") or out(be, "valve_seal") or out(be, "tilt"))


def test_homeing_terug_naar_idle_en_alles_uit(hand):
    sm, bank, step, until, be, ctx = hand
    bank.zet_coil("magneet_aan", True)
    step(2)
    bank.zet_coil("magneet_aan", False)
    bank.zet_coil("homeing_uitvoeren", True)
    step()
    assert sm.current.name == "NAAR_HOME"
    assert not out(be, "magnet")
    assert not bank.coil("homeing_uitvoeren")


def test_noodstop_in_handmatig(hand):
    sm, bank, step, until, be, ctx = hand
    bank.zet_coil("x_heen", True)
    bank.zet_coil("trilplaat_aan", True)
    step(5)
    be.set_input(io("estop_ok"), False)
    step()
    assert sm.current.name == "GESTOPT"
    assert not ctx.devices.gantry.x.is_moving()
    assert not out(be, "vibrate") and not out(be, "x_step")
    step(5)
    assert sm.current.name == "GESTOPT"  # knoppen op de HMI doen niets meer
    assert not out(be, "vibrate")


def test_y_as_niet_aangesloten_meldt_een_keer(hand, caplog):
    sm, bank, step, until, be, ctx = hand
    bank.zet_coil("y_heen", True)
    step(10)
    assert sm.current.name == "HANDMATIG"
    assert sum("y-as is niet aangesloten" in r.message for r in caplog.records) == 1
