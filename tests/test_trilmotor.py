import pytest

from picker.stepper import instellingen as cfg
from picker.stepper.trilmotor import VibrationMotor, check_settings, run_cycles
from test_stepper_driver import FakePins, FakeTime


@pytest.fixture
def pins():
    return FakePins()


def test_on_and_off(pins):
    motor = VibrationMotor(pins, "O_3")
    motor.on()
    assert pins.values["O_3"] is True
    motor.off()
    assert pins.values["O_3"] is False


def test_inverted_output(pins):
    motor = VibrationMotor(pins, "O_3", on_is_high=False)
    motor.on()
    assert pins.values["O_3"] is False
    motor.off()
    assert pins.values["O_3"] is True


def test_cycles_switch_on_n_times_and_end_off(pins):
    t = FakeTime()
    run_cycles(VibrationMotor(pins, "O_3"), times=3, on_s=2, off_s=1, sleep=t.sleep, say=lambda _: None)
    assert pins.rising_edges("O_3") == 3
    assert pins.values["O_3"] is False
    assert t.now == pytest.approx(3 * 2 + 2 * 1)  # geen wachttijd na de laatste keer uit


@pytest.mark.parametrize("name, value", [
    ("TRIL_HERHALINGEN", 0),
    ("TRIL_HERHALINGEN", 1.5),
    ("TRIL_AAN_TIJD", 0),
    ("TRIL_UIT_TIJD", -1),
    ("TRIL_UITGANG", None),
])
def test_bad_settings_are_refused(monkeypatch, name, value):
    monkeypatch.setattr(cfg, name, value)
    with pytest.raises(SystemExit):
        check_settings()


def test_default_settings_are_valid():
    check_settings()
