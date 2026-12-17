import importlib.util

import pytest
from conftest import ROOT

_spec = importlib.util.spec_from_file_location("stepper_pwm_test", ROOT / "tools" / "stepper_pwm_test.py")
spt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(spt)


class FakeOutputs:
    """Records what reached the terminals (only flushed values count)."""

    def __init__(self):
        self.pending = {}
        self.state = {}
        self.log = []  # (event, detail) in order

    def write(self, name, value):
        self.pending[name] = value

    def flush(self):
        for name, value in self.pending.items():
            if self.state.get(name) != value:
                self.log.append((name, value))
            self.state[name] = value
        self.pending.clear()


def make(out, **kw):
    sleeps = []

    def sleep(s):
        out.log.append(("sleep", s))
        sleeps.append(s)

    return spt.PwmStepper(out, "O_12", "O_13", "O_14", sleep=sleep, **kw), sleep


def test_output_and_pwm_names():
    assert spt.output_number("O_1") == 1
    assert spt.pwm_name("O_12") == "PWM_12"
    for bad in ("I_3", "O_15", "O_x", "PWM_1"):
        with pytest.raises(ValueError):
            spt.output_number(bad)


@pytest.mark.parametrize("value,hz", [(1, 40), (2, 80), (4, 160), (5, 200), (10, 400)])
def test_pwm_frequency_values(value, hz):
    freq, problems = spt.check_pwm_config("O_12", 1 << 11, value)
    assert (freq, problems) == (hz, [])


def test_config_check_reports_inactive_pwm_and_bad_frequency():
    freq, problems = spt.check_pwm_config("O_12", 1 << 10, 3)
    assert freq is None
    assert len(problems) == 2
    assert "add 2048" in problems[0]


def test_run_sets_direction_before_pulses_and_stops_after():
    out = FakeOutputs()
    motor, _ = make(out, duty=50)
    motor.run(forward=False, seconds=2.0)
    assert out.log == [
        ("O_13", False),
        ("sleep", spt.DIR_SETUP_S),
        ("PWM_12", 50),
        ("sleep", 2.0),
        ("PWM_12", 0),
    ]


def test_sequence_enables_runs_both_ways_and_ends_safe():
    out = FakeOutputs()
    motor, sleep = make(out)
    spt.run_sequence(motor, 1.5, reverse=True, sleep=sleep)
    # Alarm reset: disabled (active low: ON = off), wait, then enabled, before any pulse.
    assert out.log[:4] == [
        ("O_14", True),
        ("sleep", spt.ALARM_RESET_S),
        ("O_14", False),
        ("sleep", spt.DRIVER_STARTUP_S),
    ]
    events = [e for e in out.log if e[0] != "sleep"]
    assert ("O_13", True) in events and ("O_13", False) in events
    assert out.state["PWM_12"] == 0
    assert out.state["O_14"] is True  # driver disabled at the end


def test_interrupt_while_running_still_ends_safe():
    out = FakeOutputs()

    def sleep(s):
        if out.state.get("PWM_12"):
            raise KeyboardInterrupt

    motor = spt.PwmStepper(out, "O_12", "O_13", "O_14", sleep=sleep)
    with pytest.raises(KeyboardInterrupt):
        spt.run_sequence(motor, 5, reverse=True, sleep=sleep)
    assert out.state["PWM_12"] == 0
    assert out.state["O_14"] is True


def test_enable_active_high_and_no_enable_wire():
    out = FakeOutputs()
    motor, _ = make(out, enable_active_low=False)
    motor.enable(True)
    assert out.state["O_14"] is True
    motor.off()
    assert out.state["O_14"] is False

    out = FakeOutputs()
    motor = spt.PwmStepper(out, "O_12", "O_13", None, sleep=lambda s: None)
    motor.enable(True)
    motor.off()
    assert "O_14" not in out.state


def test_duty_must_leave_a_pulse():
    for duty in (0, 100):
        with pytest.raises(ValueError):
            spt.PwmStepper(FakeOutputs(), "O_12", "O_13", None, duty=duty)
