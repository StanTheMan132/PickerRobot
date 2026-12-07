import pytest

from picker.kleppen import instellingen as cfg
from picker.kleppen.aansturen import all_off, check_settings, run_valves_one_by_one, selected_valves
from test_stepper_driver import FakePins, FakeTime

VALVES = [("klep 1", "O_5"), ("klep 2", "O_6"), ("klep 3", "O_7")]


@pytest.fixture
def pins():
    return FakePins()


def test_never_more_than_one_valve_on(pins):
    run_valves_one_by_one(pins, VALVES, on_s=3, off_s=1, sleep=FakeTime().sleep, say=lambda _: None)
    outputs = [o for _, o in VALVES]
    for snapshot in pins.flushed:
        assert sum(snapshot.get(o, False) for o in outputs) <= 1
    for o in outputs:
        assert pins.rising_edges(o) == 1
        assert pins.values[o] is False


def test_each_valve_on_for_on_time(pins):
    t = FakeTime()
    run_valves_one_by_one(pins, VALVES, on_s=3, off_s=1, sleep=t.sleep, say=lambda _: None)
    assert t.now == pytest.approx(3 * 3 + 2 * 1)  # geen wachttijd na de laatste klep


def test_all_off_switches_valves_before_main(pins):
    for o in ["O_4", "O_5", "O_6", "O_7"]:
        pins.values[o] = True
    all_off(pins, "O_4", VALVES)
    assert pins.flushed[0]["O_4"] is True  # main nog aan terwijl de kleppen uitgaan
    assert not any(pins.values[o] for o in ["O_4", "O_5", "O_6", "O_7"])


def test_only_one_valve_selected(monkeypatch):
    monkeypatch.setattr(cfg, "KLEPPEN", VALVES)
    monkeypatch.setattr(cfg, "ALLEEN_KLEP", "klep 2")
    assert selected_valves() == [("klep 2", "O_6")]


@pytest.mark.parametrize("name, value", [
    ("ALLEEN_KLEP", "bestaat niet"),
    ("KLEPPEN", []),
    ("KLEPPEN", [("klep 1", "O_4")]),  # zelfde klem als de main klep
    ("KLEP_AAN_TIJD", 0),
    ("MAIN_WACHTTIJD", -1),
])
def test_bad_settings_are_refused(monkeypatch, name, value):
    monkeypatch.setattr(cfg, name, value)
    with pytest.raises(SystemExit):
        check_settings()


def test_default_settings_are_valid():
    check_settings()
