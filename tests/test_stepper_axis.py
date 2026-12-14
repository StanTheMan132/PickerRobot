"""Stappenmotor-as die elke PLC-cyclus één flank maakt (niet blokkerend)."""

import pytest
from conftest import INPUTS, OUTPUTS, all_io_names, io

from picker.devices import StepperAxis
from picker.io.backend import MemoryBackend
from picker.io.signals import Signals

CYCLE = 0.010


@pytest.fixture
def rig(clock):
    be = MemoryBackend(all_io_names())
    sig = Signals(be, INPUTS, OUTPUTS)
    axis = StepperAxis(sig, "x", "endstop_x", clock=clock, dir_setup_s=0.02)
    rising = []

    def run(seconds):
        for _ in range(round(seconds / CYCLE)):
            before = be.read(io("x_step"))
            axis.tick()
            if be.read(io("x_step")) and not before:
                rising.append(clock.now)
            clock.now += CYCLE

    return axis, be, run, rising


def test_jog_heen_makes_pulses_at_rate(rig):
    axis, be, run, rising = rig
    axis.jog(+1, 50)
    run(1.0)
    assert be.read(io("x_dir"))  # heen = DIR aan
    assert 45 <= len(rising) <= 50  # 50/s, minus de wachttijd na DIR
    assert axis.position == len(rising)


def test_stop_leaves_step_low(rig):
    axis, be, run, rising = rig
    axis.jog(+1, 50)
    run(0.1)
    axis.stop()
    n = len(rising)
    run(0.2)
    assert len(rising) == n
    assert not be.read(io("x_step"))


def test_terug_stops_at_endstop(rig):
    axis, be, run, rising = rig
    axis.jog(-1, 50)
    run(0.2)
    assert axis.position < 0 and not be.read(io("x_dir"))
    be.set_input(io("endstop_x"), True)
    run(0.1)
    assert not axis.is_moving()
    assert not be.read(io("x_step"))


def test_home_sets_position_zero(rig):
    axis, be, run, rising = rig
    axis.jog(+1, 50)
    run(0.3)
    axis.home(25)
    run(0.3)
    assert not axis.homed
    be.set_input(io("endstop_x"), True)
    run(0.05)
    assert axis.homed and axis.position == 0


def test_direction_change_waits_before_pulsing(rig, clock):
    axis, be, run, rising = rig
    axis.jog(+1, 50)
    run(0.2)
    axis.jog(-1, 50)
    t_change = clock.now
    run(0.2)
    first_back = [t for t in rising if t >= t_change][0]
    assert first_back - t_change >= 0.02 - 1e-9


def test_enable_inverted_like_the_cl57y(rig):
    axis, be, run, rising = rig
    axis.driver(True)
    assert not be.read(io("x_enable"))  # driver aan = ENABLE-uitgang uit
    axis.driver(False)
    assert be.read(io("x_enable"))
