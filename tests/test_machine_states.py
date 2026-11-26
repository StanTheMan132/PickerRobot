"""Main machine skeleton: turn on, reset and start as worked examples."""

import pytest
from conftest import io

from picker.cycle import Cycle
from picker.states.machine import build_machine

DT = 0.05


@pytest.fixture
def run(ctx, backend, clock):
    backend.set_input(io("estop_ok"), True)
    sm = build_machine(clock)
    cyc = Cycle(ctx, [sm])

    def step(n=1):
        for _ in range(n):
            cyc.step()
            clock.now += DT

    def press(btn):
        backend.set_input(io(btn), True)
        step()
        backend.set_input(io(btn), False)
        step()

    return sm, step, press


def test_builds():
    build_machine()


def test_turn_on_puts_outputs_safe_and_ends_ready(ctx, backend, run):
    sm, step, press = run
    ctx.signals.out("vibrate", True)
    step(3)
    assert sm.current.name == "GEREED"
    assert not backend.read(io("vibrate"))


def test_start_and_stop(run):
    sm, step, press = run
    step(3)
    press("start_btn")
    assert sm.current.name == "ACTIEF"
    press("stop_btn")
    assert sm.current.name == "GEREED"


def test_start_ignored_unless_ready(ctx, run):
    sm, step, press = run
    step(3)
    ctx.raise_fault("X", "test")
    step()
    press("start_btn")
    assert sm.current.name == "FOUT"


def test_estop_from_any_state_then_reset(backend, run):
    sm, step, press = run
    step(3)
    press("start_btn")
    backend.set_input(io("estop_ok"), False)
    step()
    assert sm.current.name == "NOODSTOP"
    on = [n for n in ("magnet", "vibrate", "tilt", "valve_z") if backend.read(io(n))]
    assert on == []
    press("reset_btn")
    assert sm.current.name == "NOODSTOP"  # contact still open
    backend.set_input(io("estop_ok"), True)
    press("reset_btn")
    assert sm.current.name in ("OPSTARTEN", "GEREED")


def test_fault_reset_refused_while_cause_present(ctx, backend, run):
    sm, step, press = run
    step(3)
    backend.set_input(io("axis_fault"), True)
    step()
    assert sm.current.name == "FOUT"
    backend.set_input(io("reset_btn"), True)
    step()
    assert sm.current.name == "FOUT"
    backend.set_input(io("reset_btn"), False)
    backend.set_input(io("axis_fault"), False)
    step()
    press("reset_btn")
    assert sm.current.name in ("OPSTARTEN", "GEREED")
    assert ctx.fault is None


def test_estop_reset_with_active_fault_goes_to_fout(ctx, backend, run):
    sm, step, press = run
    step(3)
    backend.set_input(io("estop_ok"), False)
    step()
    ctx.raise_fault("X", "during estop")
    backend.set_input(io("estop_ok"), True)
    backend.set_input(io("reset_btn"), True)
    step()
    assert sm.current.name == "FOUT"
