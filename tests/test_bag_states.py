"""Bag module skeleton: idle plus its own E-stop/fault states."""

import pytest
from conftest import io

from picker.states.bag import build_bag

DT = 0.05


@pytest.fixture
def sm(clock):
    return build_bag(clock)


def tick(sm, ctx, clock, n=1):
    for _ in range(n):
        sm.tick(ctx)
        clock.now += DT


def test_builds():
    build_bag()


def test_idle_after_start(sm, ctx, clock, backend):
    backend.set_input(io("estop_ok"), True)
    tick(sm, ctx, clock, 3)
    assert sm.current.name == "ZAK_WACHT"


def test_estop_then_reset(sm, ctx, clock, backend):
    backend.set_input(io("estop_ok"), True)
    tick(sm, ctx, clock)
    backend.set_input(io("estop_ok"), False)
    tick(sm, ctx, clock)
    assert sm.current.name == "ZAK_NOODSTOP"
    backend.set_input(io("estop_ok"), True)
    ctx.cmd.reset = True
    tick(sm, ctx, clock)
    assert sm.current.name == "ZAK_WACHT"


def test_fault_left_when_cleared(sm, ctx, clock, backend):
    backend.set_input(io("estop_ok"), True)
    tick(sm, ctx, clock)
    ctx.raise_fault("X", "test")
    tick(sm, ctx, clock)
    assert sm.current.name == "ZAK_FOUT"
    ctx.fault = None
    tick(sm, ctx, clock)
    assert sm.current.name == "ZAK_WACHT"
