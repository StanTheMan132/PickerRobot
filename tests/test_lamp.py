"""Test: signaallamp rood / geel / groen (picker/lamp)."""

import pytest

from picker.lamp import instellingen as cfg
from picker.lamp.kleuren import Lamp, check_settings, run_all_on, run_blink, run_one_by_one
from test_stepper_driver import FakeTime

OUTPUTS = {"rood": "O_10", "geel": "O_9", "groen": "O_8"}


class FakePins:
    """Remembers what reached the terminals at every flush."""

    def __init__(self):
        self.values = {}
        self.flushed = []

    def write(self, name, value):
        self.values[name] = value

    def flush(self):
        self.flushed.append({c: self.values.get(o, False) for c, o in OUTPUTS.items()})

    def lit(self):
        """Per flush: which colours were on."""
        return [tuple(c for c, on in state.items() if on) for state in self.flushed]


def quiet(_):
    pass


@pytest.fixture
def lamp():
    return Lamp(FakePins(), dict(OUTPUTS))


def test_default_wiring():
    assert (cfg.ROOD, cfg.GEEL, cfg.GROEN) == ("O_10", "O_9", "O_8")


def test_show_turns_only_given_colours_on(lamp):
    lamp.show("rood", "groen")
    assert lamp.pins.values == {"O_10": True, "O_9": False, "O_8": True}
    lamp.off()
    assert not any(lamp.pins.values.values())


def test_one_by_one_order_and_timing(lamp):
    t = FakeTime()
    run_one_by_one(lamp, ["rood", "geel", "groen"], on_s=2, off_s=0.5, repeats=2, sleep=t.sleep, say=quiet)
    assert lamp.pins.lit() == [("rood",), (), ("geel",), (), ("groen",), ()] * 2
    assert t.now == pytest.approx(6 * 2 + 5 * 0.5)  # geen wachttijd na de laatste kleur


def test_blink(lamp):
    t = FakeTime()
    run_blink(lamp, ["geel"], times=3, on_s=0.5, off_s=0.25, sleep=t.sleep, say=quiet)
    assert lamp.pins.lit() == [("geel",), ()] * 3
    assert t.now == pytest.approx(3 * 0.5 + 2 * 0.25)


def test_all_on(lamp):
    t = FakeTime()
    run_all_on(lamp, 5, sleep=t.sleep, say=quiet)
    assert lamp.pins.lit() == [("rood", "geel", "groen"), ()]
    assert t.now == 5


def test_settings_file_is_valid():
    check_settings()


@pytest.mark.parametrize(
    "name, value",
    [
        ("WELKE_TEST", "disco"),
        ("ROOD", "I_10"),
        ("GEEL", "O_10"),  # zelfde klem als rood
        ("HERHALINGEN", 0),
        ("KLEUREN", ["paars"]),
        ("AAN_TIJD", 0),
    ],
)
def test_bad_settings_stop_with_message(monkeypatch, name, value):
    monkeypatch.setattr(cfg, name, value)
    with pytest.raises(SystemExit):
        check_settings()
