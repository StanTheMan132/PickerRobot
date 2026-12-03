import pytest

from picker.stepper import DriverAlarm, StepperDriver


class FakePins:
    """Records what reaches the hardware: one snapshot of all outputs per flush."""

    def __init__(self):
        self.values: dict[str, bool] = {}
        self.flushed: list[dict[str, bool]] = []

    def read(self, name):
        return self.values.get(name, False)

    def write(self, name, value):
        self.values[name] = bool(value)

    def flush(self):
        self.flushed.append(dict(self.values))

    def rising_edges(self, name):
        levels = [s.get(name, False) for s in self.flushed]
        return sum(1 for a, b in zip([False, *levels], levels) if b and not a)


class FakeTime:
    def __init__(self):
        self.now = 0.0

    def sleep(self, s):
        self.now += s

    def clock(self):
        return self.now


@pytest.fixture
def pins():
    return FakePins()


@pytest.fixture
def t():
    return FakeTime()


@pytest.fixture
def motor(pins, t):
    return StepperDriver(pins, "O_12", "O_13", "O_14", sleep=t.sleep, clock=t.clock)


def test_forward_move_gives_one_pulse_per_step(motor, pins):
    assert motor.move(5, rate_hz=20) == 5
    assert pins.rising_edges("O_12") == 5
    assert pins.values["O_13"] is True
    assert pins.values["O_12"] is False


def test_negative_steps_set_dir_low(motor, pins):
    assert motor.move(-3, rate_hz=20) == -3
    assert pins.values["O_13"] is False
    assert pins.rising_edges("O_12") == 3


def test_dir_is_set_before_first_pulse(motor, pins):
    motor.move(1, rate_hz=20)
    first_step = next(i for i, s in enumerate(pins.flushed) if s.get("O_12"))
    assert "O_13" in pins.flushed[first_step - 1]


def test_rate_sets_duration(motor, t):
    motor.move(10, rate_hz=20)
    assert t.now == pytest.approx(motor.dir_setup_s + 10 / 20)


def test_rate_too_high_for_pulse_width_is_refused(motor):
    with pytest.raises(ValueError):
        motor.move(10, rate_hz=100)  # 10 ms high + 10 ms low = 50 Hz max


def test_stop_input_ends_move_early(pins, t):
    motor = StepperDriver(pins, "O_12", "O_13", sleep=t.sleep, clock=t.clock)
    original_flush = pins.flush

    def flush_and_hit_endstop_after_3():
        original_flush()
        if pins.rising_edges("O_12") == 3:
            pins.values["I_5"] = True

    pins.flush = flush_and_hit_endstop_after_3
    assert motor.move(10, rate_hz=20, stop_input="I_5") == 3


def test_alarm_during_move_raises_with_steps_done(pins, t):
    motor = StepperDriver(pins, "O_12", "O_13", alarm_input="I_9", sleep=t.sleep, clock=t.clock)
    original_flush = pins.flush

    def flush_and_alarm_after_4():
        original_flush()
        if pins.rising_edges("O_12") == 4:
            pins.values["I_9"] = True

    pins.flush = flush_and_alarm_after_4
    with pytest.raises(DriverAlarm) as e:
        motor.move(-10, rate_hz=20)
    assert e.value.steps_done == -4


def test_alarm_active_low(pins, t):
    motor = StepperDriver(pins, "O_12", "O_13", alarm_input="I_9", alarm_level=False, sleep=t.sleep, clock=t.clock)
    assert motor.in_alarm()  # input off = alarm
    pins.values["I_9"] = True
    assert motor.move(3, rate_hz=20) == 3


def test_left_and_right_use_opposite_dir(motor, pins):
    assert motor.move_left(4, rate_hz=20) == 4
    assert pins.values["O_13"] is True
    assert motor.move_right(4, rate_hz=20) == 4
    assert pins.values["O_13"] is False
    assert pins.rising_edges("O_12") == 8


def test_left_inverted_swaps_dir(pins, t):
    motor = StepperDriver(pins, "O_12", "O_13", left_is_dir_high=False, sleep=t.sleep, clock=t.clock)
    motor.move_left(2, rate_hz=20)
    assert pins.values["O_13"] is False


def test_enable_and_off(motor, pins):
    motor.enable(True)
    assert pins.values["O_14"] is True
    motor.off()
    assert pins.values["O_14"] is False
    assert pins.values["O_12"] is False


def test_enable_inverted(pins, t):
    motor = StepperDriver(pins, "O_12", "O_13", "O_14", enable_inverted=True, sleep=t.sleep, clock=t.clock)
    motor.enable(True)
    assert pins.values["O_14"] is False
    motor.off()
    assert pins.values["O_14"] is True
