"""Test: vullen tot STOP_BIJ_BAR, dan alles uit (picker/kleppen/vullen.py)."""

import pytest

from picker.kleppen import instellingen as cfg
from picker.kleppen.vullen import all_outputs, check_settings, fill_until, vent
from test_stepper_driver import FakeTime


class FakeAir:
    """Pressure rises ``bar_per_s`` while HEEN is on (MAIN is always on). Logs every flush."""

    def __init__(self, clock: FakeTime, bar_per_s: float) -> None:
        self.clock = clock
        self.bar_per_s = bar_per_s
        self.bar = 0.0
        self.outputs = {name: False for name in all_outputs()}
        self.pending = dict(self.outputs)
        self.flushes = []
        self._last = 0.0

    def _update(self):
        now = self.clock.now
        if self.outputs[cfg.VUL_KLEP_HEEN]:
            self.bar += (now - self._last) * self.bar_per_s
        self._last = now

    def read_value(self, name):
        assert name == cfg.MEET_INGANG
        self._update()
        return int(self.bar / cfg.MAX_DRUK_BAR * cfg.MEET_MV_BIJ_MAX)

    def write(self, name, value):
        self.pending[name] = value

    def flush(self):
        self._update()
        self.outputs = dict(self.pending)
        self.flushes.append(dict(self.outputs))


def quiet(_):
    pass


def test_default_wiring_and_setpoint():
    assert (cfg.VUL_KLEP_HEEN, cfg.VUL_KLEP_TERUG, cfg.STOP_BIJ_BAR) == ("O_5", "O_7", 8.0)


def test_stops_everything_at_setpoint():
    t = FakeTime()
    air = FakeAir(t, bar_per_s=2.0)  # 4 bar after 2 s
    reached, bar, elapsed = fill_until(air, 4.0, max_s=10, interval_s=0.02, sleep=t.sleep, clock=t.clock, say=quiet)
    assert reached
    assert bar >= 4.0
    assert elapsed == pytest.approx(2.0, abs=0.05)
    assert not any(air.outputs.values())  # alles uit


def test_heen_and_terug_never_on_together():
    t = FakeTime()
    air = FakeAir(t, bar_per_s=2.0)
    fill_until(air, 4.0, max_s=10, interval_s=0.02, sleep=t.sleep, clock=t.clock, say=quiet)
    assert all(not (s[cfg.VUL_KLEP_HEEN] and s[cfg.VUL_KLEP_TERUG]) for s in air.flushes)
    assert air.flushes[0] == {cfg.VUL_KLEP_HEEN: True, cfg.VUL_KLEP_TERUG: False}


def test_main_valve_is_never_touched():
    assert cfg.MAIN_KLEP_UITGANG not in all_outputs()


def test_gives_up_after_max_time():
    t = FakeTime()
    air = FakeAir(t, bar_per_s=0.1)  # lek: haalt 4 bar nooit binnen 10 s
    reached, bar, elapsed = fill_until(air, 4.0, max_s=10, interval_s=0.02, sleep=t.sleep, clock=t.clock, say=quiet)
    assert not reached
    assert elapsed == pytest.approx(10, abs=0.05)
    assert not any(air.outputs.values())


def test_everything_off_when_interrupted():
    t = FakeTime()
    air = FakeAir(t, bar_per_s=1.0)

    def stop(_):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        fill_until(air, 4.0, max_s=10, interval_s=0.02, sleep=stop, clock=t.clock, say=quiet)
    assert not any(air.outputs.values())


def test_vent_switches_to_terug_then_off():
    t = FakeTime()
    air = FakeAir(t, bar_per_s=0)
    vent(air, 2, sleep=t.sleep)
    assert air.flushes == [
        {cfg.VUL_KLEP_HEEN: False, cfg.VUL_KLEP_TERUG: True},
        {cfg.VUL_KLEP_HEEN: False, cfg.VUL_KLEP_TERUG: False},
    ]
    assert t.now == 2


def test_settings_file_is_valid():
    check_settings()


@pytest.mark.parametrize(
    "name, value",
    [
        ("VUL_KLEP_HEEN", "I_5"),
        ("VUL_KLEP_TERUG", "O_5"),  # zelfde klem als heen
        ("STOP_BIJ_BAR", 0),
        ("STOP_BIJ_BAR", 11),  # boven het meetbereik
        ("START_MAX_BAR", 9),  # boven STOP_BIJ_BAR
        ("MAX_VUL_TIJD", 0),
        ("VUL_MEET_INTERVAL", 0),
    ],
)
def test_bad_settings_are_refused(monkeypatch, name, value):
    monkeypatch.setattr(cfg, name, value)
    with pytest.raises(SystemExit):
        check_settings()
