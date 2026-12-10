import pytest

from picker.magneet import instellingen as cfg
from picker.magneet.pwm import PwmMagnet, check_settings, pwm_bit, pwm_name, run_peak_hold, run_strengths
from test_stepper_driver import FakeTime


class FakePwmPins:
    """Records every PWM value that reaches the hardware (one entry per flush)."""

    def __init__(self):
        self.values: dict[str, int] = {}
        self.flushed: list[dict[str, int]] = []

    def write_value(self, name, value):
        self.values[name] = value

    def flush(self):
        self.flushed.append(dict(self.values))

    def history(self, name):
        return [s.get(name, 0) for s in self.flushed]


@pytest.fixture
def pins():
    return FakePwmPins()


def quiet(_):
    pass


def test_pwm_name_and_bit():
    assert pwm_name("O_1") == "PWM_1"
    assert pwm_name("O_12") == "PWM_12"
    assert pwm_bit("O_1") == 1
    assert pwm_bit("O_3") == 4


def test_magnet_writes_percent_to_pwm_value(pins):
    magnet = PwmMagnet(pins, "O_2")
    magnet.set_percent(60)
    assert pins.values["PWM_2"] == 60
    magnet.off()
    assert pins.values["PWM_2"] == 0


@pytest.mark.parametrize("bad", [-1, 101])
def test_magnet_refuses_out_of_range(pins, bad):
    with pytest.raises(ValueError):
        PwmMagnet(pins, "O_1").set_percent(bad)


def test_strengths_in_order_with_off_in_between(pins):
    t = FakeTime()
    run_strengths(PwmMagnet(pins, "O_1"), [100, 50, 20], on_s=5, off_s=2, sleep=t.sleep, say=quiet)
    assert pins.history("PWM_1") == [100, 0, 50, 0, 20, 0]
    assert t.now == pytest.approx(3 * 5 + 2 * 2)  # geen wachttijd na de laatste stap


def test_strengths_repeated(pins):
    run_strengths(PwmMagnet(pins, "O_1"), [80, 40], on_s=1, off_s=1, repeats=2,
                  sleep=FakeTime().sleep, say=quiet)
    assert [v for v in pins.history("PWM_1") if v] == [80, 40, 80, 40]
    assert pins.values["PWM_1"] == 0


def test_peak_then_hold_then_off(pins):
    t = FakeTime()
    run_peak_hold(PwmMagnet(pins, "O_1"), peak=100, peak_s=0.5, hold=30, hold_s=4, off_s=2,
                  repeats=2, sleep=t.sleep, say=quiet)
    assert pins.history("PWM_1") == [100, 30, 0, 100, 30, 0]
    assert t.now == pytest.approx(2 * (0.5 + 4) + 2)


@pytest.mark.parametrize("name, value", [
    ("WELKE_TEST", "iets"),
    ("MAGNEET_UITGANG", "PWM_1"),
    ("MAGNEET_UITGANG", None),
    ("HERHALINGEN", 0),
    ("UIT_TIJD", -1),
    ("STERKTES", []),
    ("STERKTES", [50, 120]),
    ("AAN_TIJD", 0),
])
def test_bad_settings_are_refused(monkeypatch, name, value):
    monkeypatch.setattr(cfg, "WELKE_TEST", "sterkte")
    monkeypatch.setattr(cfg, name, value)
    with pytest.raises(SystemExit):
        check_settings()


@pytest.mark.parametrize("name, value", [
    ("PIEK_STERKTE", 150),
    ("HOUD_STERKTE", -5),
    ("PIEK_TIJD", 0),
])
def test_bad_peak_hold_settings_are_refused(monkeypatch, name, value):
    monkeypatch.setattr(cfg, "WELKE_TEST", "piek-houd")
    monkeypatch.setattr(cfg, name, value)
    with pytest.raises(SystemExit):
        check_settings()


@pytest.mark.parametrize("test", ["sterkte", "piek-houd"])
def test_default_settings_are_valid(monkeypatch, test):
    monkeypatch.setattr(cfg, "WELKE_TEST", test)
    check_settings()
