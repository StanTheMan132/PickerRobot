"""Test: uitgangen op een ingang en op tijd, en de stappenmotor tegelijk (picker/pinnen)."""

import threading

import pytest

from picker.pinnen import instellingen as cfg
from picker.pinnen import stappenmotor
from picker.pinnen.aan_uit import Button, check_settings, run, timer_on


class FakePins:
    def __init__(self):
        self.inputs = {"I_4": False}
        self.values = {}

    def read(self, name):
        return self.inputs[name]

    def write(self, name, value):
        self.values[name] = value

    def flush(self):
        pass


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, s):
        self.now += s


def simulate(pins, seconds, events=None, mode="wisselen"):
    """Draai run() ``seconds`` s; ``events`` = {tijd: ingang} zet I_4 op die tijd. Geeft {tijd: uitgangen}."""
    clock, events, seen = Clock(), dict(events or {}), {}

    def keep_going():
        for t in [t for t in events if t <= clock.now + 1e-9]:
            pins.inputs["I_4"] = events.pop(t)
        seen[round(clock.now, 2)] = dict(pins.values)
        return clock.now < seconds

    run(pins, "I_4", ["O_4", "O_7"], ["O_6"], 5, 5, 0.05, Button(mode, 0.2),
        clock=clock, sleep=clock.sleep, say=lambda _: None, keep_going=keep_going)
    return seen


def test_timer_begint_aan():
    assert timer_on(0, 5, 5) and timer_on(4.9, 5, 5)
    assert not timer_on(5, 5, 5) and not timer_on(9.9, 5, 5)
    assert timer_on(10, 5, 5)


def test_o6_op_tijd_los_van_de_ingang():
    seen = simulate(FakePins(), 21)
    assert seen[1.0]["O_6"] and not seen[6.0]["O_6"] and seen[11.0]["O_6"]
    assert not seen[1.0]["O_4"] and not seen[1.0]["O_7"]  # geen signaal: uit


def test_knop_wisselen():
    # druk op 2 s (los op 2,3 s): aan. Druk op 7 s (los op 7,3 s): uit.
    seen = simulate(FakePins(), 12, events={2.0: True, 2.3: False, 7.0: True, 7.3: False})
    assert not seen[1.0]["O_4"]
    assert seen[3.0]["O_4"] and seen[3.0]["O_7"]
    assert seen[6.0]["O_4"] and not seen[6.0]["O_6"]  # O_6 loopt gewoon door
    assert not seen[8.0]["O_4"] and not seen[8.0]["O_7"]


def test_knop_dendert_telt_een_keer():
    # contact springt 3x binnen 0,1 s: telt als één druk
    seen = simulate(FakePins(), 4, events={1.0: True, 1.05: False, 1.1: True, 1.15: False, 1.2: True, 1.5: False})
    assert seen[3.0]["O_4"]


def test_knop_vasthouden():
    seen = simulate(FakePins(), 12, events={2.0: True, 7.0: False}, mode="vasthouden")
    assert not seen[1.0]["O_4"]
    assert seen[3.0]["O_4"] and seen[3.0]["O_7"]
    assert seen[6.0]["O_4"] and not seen[6.0]["O_6"]  # O_6 loopt gewoon door
    assert not seen[8.0]["O_4"] and not seen[8.0]["O_7"]


def test_instellingen_kloppen():
    check_settings()
    assert cfg.INGANG == "I_4" and cfg.KNOP_WERKING == "vasthouden"
    assert cfg.OP_INGANG == ["O_4", "O_7"] and cfg.OP_TIJD == []
    assert (cfg.AAN_TIJD, cfg.UIT_TIJD) == (5, 5)



# --- stappenmotor tegelijk ------------------------------------------------------


def test_geen_overlap_met_de_motor():
    stappenmotor.check_no_overlap([cfg.INGANG, *cfg.OP_INGANG, *cfg.OP_TIJD])
    assert {"O_12", "O_13", "O_14"} <= stappenmotor.motor_terminals()


def test_overlap_geeft_fout():
    with pytest.raises(SystemExit, match="O_12"):
        stappenmotor.check_no_overlap(["I_4", "O_12"])


def test_motor_heen_terug_steeds_opnieuw_tot_stop():
    stop, moves = threading.Event(), []

    def move(motor, label, side, pulses):
        moves.append(label)
        if len(moves) == 5:
            stop.set()
        return True

    stappenmotor.motor_cfg.WACHTTIJD, oud = 0, stappenmotor.motor_cfg.WACHTTIJD
    try:
        stappenmotor.run_motor(None, stop, repeat=True, move=move, say=lambda _: None)
    finally:
        stappenmotor.motor_cfg.WACHTTIJD = oud
    assert moves == ["HEEN", "TERUG", "HEEN", "TERUG", "HEEN"]


def test_motor_stopt_midden_in_beweging():
    class Fake:
        def read(self, n): return False
        def write(self, n, v): pass
        def flush(self): pass

    stop = threading.Event()
    mp = stappenmotor.MotorPins(stappenmotor.SharedPins(Fake()), stop)
    mp.flush()
    stop.set()
    with pytest.raises(stappenmotor.MotorStopped):
        mp.flush()
