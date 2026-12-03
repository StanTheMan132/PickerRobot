import pytest

from picker.stepper import StepperDriver, instellingen as cfg
from picker.stepper.positie import Position
from test_stepper_driver import FakePins, FakeTime


@pytest.fixture
def pins():
    return FakePins()


@pytest.fixture
def position(pins, monkeypatch):
    monkeypatch.setattr(cfg, "PULSEN_PER_MM", 3)
    monkeypatch.setattr(cfg, "STOP_INGANG", None)
    monkeypatch.setattr(cfg, "SNELHEID", 20)
    t = FakeTime()
    motor = StepperDriver(pins, "O_12", "O_13", sleep=t.sleep, clock=t.clock)  # links = DIR aan
    return Position(motor)


def test_starts_at_zero(position):
    assert position.mm() == 0


def test_positive_goes_left_and_counts_pulses(position, pins):
    assert position.go_to(100, "A")
    assert pins.rising_edges("O_12") == 300  # 100 mm x 3 pulsen
    assert pins.values["O_13"] is True  # links
    assert position.mm() == 100


def test_back_to_start_goes_right_same_amount(position, pins):
    position.go_to(100, "A")
    assert position.go_to(0, "start")
    assert pins.rising_edges("O_12") == 600
    assert pins.values["O_13"] is False  # rechts
    assert position.mm() == 0


def test_negative_goes_right(position, pins):
    position.go_to(-10, "A")
    assert pins.values["O_13"] is False
    assert position.pulses == -30


def test_go_to_uses_current_position(position, pins):
    position.go_to(100, "A")
    position.go_to(40, "B")  # 60 mm terug naar rechts
    assert pins.rising_edges("O_12") == 300 + 180
    assert position.mm() == 40
