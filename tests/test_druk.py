import pytest

from picker.kleppen import instellingen as cfg
from picker.kleppen.druk import check_settings, measure, mv_to_bar
from test_stepper_driver import FakeTime


class FakeAnalog:
    def __init__(self, mv: int) -> None:
        self.mv = mv

    def read_value(self, name: str) -> int:
        return self.mv


def test_mv_to_bar_default_0_10_volt():
    assert mv_to_bar(0) == pytest.approx(0)
    assert mv_to_bar(4500) == pytest.approx(4.5)
    assert mv_to_bar(10000) == pytest.approx(10)


def test_mv_to_bar_with_offset(monkeypatch):
    monkeypatch.setattr(cfg, "MEET_MV_BIJ_0_BAR", 1000)
    monkeypatch.setattr(cfg, "MEET_MV_BIJ_MAX", 5000)
    assert mv_to_bar(3000) == pytest.approx(5)


def test_measure_prints_every_interval():
    t = FakeTime()
    lines = []
    measure(FakeAnalog(2000), duration_s=5, interval_s=1, sleep=t.sleep, say=lines.append)
    assert len(lines) == 5
    assert "2.00 bar" in lines[0]
    assert t.now == pytest.approx(5)


@pytest.mark.parametrize("name, value", [
    ("MEET_INGANG", ""),
    ("MAX_DRUK_BAR", 0),
    ("MEET_MV_BIJ_MAX", 0),
    ("MEET_INTERVAL", 0),
    ("MEET_DUUR", 0),
])
def test_bad_settings_are_refused(monkeypatch, name, value):
    monkeypatch.setattr(cfg, name, value)
    with pytest.raises(SystemExit):
        check_settings()


def test_default_settings_are_valid():
    check_settings()
