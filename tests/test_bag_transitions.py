import pytest
from conftest import io

from picker.cycle import Cycle
from picker.states.bag import build_bag_machine
from picker.states.main import build_main_machine

DT = 0.05


@pytest.fixture
def bag(clock):
    return build_bag_machine(clock)


@pytest.fixture
def ready(ctx, backend):
    backend.set_input(io("estop_ok"), True)
    backend.set_input(io("bag_present"), True)
    return ctx


def tick(sm, ctx, clock, n=1):
    for _ in range(n):
        sm.tick(ctx)
        clock.now += DT


def run_until(sm, ctx, clock, state, max_ticks=500):
    for _ in range(max_ticks):
        if sm.current.name == state and sm._started:
            return
        tick(sm, ctx, clock)
    raise AssertionError(f"never reached {state}, stuck in {sm.current.name}")


def test_all_targets_valid():
    build_bag_machine()


def test_full_bag_cycle(bag, ready, clock, backend):
    run_until(bag, ready, clock, "WACHT_OP_VULLING")
    assert ready.bag_ready
    tick(bag, ready, clock, 5)
    assert bag.current.name == "WACHT_OP_VULLING"
    ready.bag_filled = True
    tick(bag, ready, clock)
    assert bag.current.name == "SEALEN"
    assert not ready.bag_filled
    assert backend.read(io("valve_seal"))
    run_until(bag, ready, clock, "ZAK_AANVOEREN")
    assert not backend.read(io("valve_seal"))


def test_feed_until_bag_present(bag, ctx, clock, backend):
    backend.set_input(io("estop_ok"), True)
    tick(bag, ctx, clock, 5)
    assert bag.current.name == "ZAK_AANVOEREN"
    assert backend.read(io("bag_feed"))
    backend.set_input(io("bag_present"), True)
    tick(bag, ctx, clock)
    assert bag.current.name == "ZAK_OPENEN"
    assert not backend.read(io("bag_feed"))


def test_bag_ready_cleared_when_leaving_wait(bag, ready, clock):
    run_until(bag, ready, clock, "WACHT_OP_VULLING")
    ready.bag_filled = True
    tick(bag, ready, clock)
    assert not ready.bag_ready


def test_reject_feeds_new_bag(bag, ready, clock):
    run_until(bag, ready, clock, "WACHT_OP_VULLING")
    ready.bag_reject = True
    tick(bag, ready, clock)
    assert bag.current.name == "ZAK_AANVOEREN"
    assert not ready.bag_reject
    assert not ready.bag_ready


def test_estop_then_reset_starts_new_bag(bag, ready, clock, backend):
    run_until(bag, ready, clock, "WACHT_OP_VULLING")
    backend.set_input(io("estop_ok"), False)
    tick(bag, ready, clock)
    assert bag.current.name == "ZAK_NOODSTOP"
    assert not ready.bag_ready
    ready.cmd.reset = True
    tick(bag, ready, clock)
    assert bag.current.name == "ZAK_NOODSTOP"  # contact still open
    backend.set_input(io("estop_ok"), True)
    tick(bag, ready, clock)
    assert bag.current.name == "ZAK_AANVOEREN"


def test_fault_reset_same_cycle_as_main(ready, clock, backend):
    for name in ("endstop_x", "endstop_y"):
        backend.set_input(io(name), True)
    main, bag = build_main_machine(clock), build_bag_machine(clock)
    cyc = Cycle(ready, [main, bag])
    for _ in range(5):
        cyc.step()
    ready.raise_fault("X", "test")
    cyc.step()
    assert (main.current.name, bag.current.name) == ("FOUT", "ZAK_FOUT")
    backend.set_input(io("reset_btn"), True)
    cyc.step()
    assert (main.current.name, bag.current.name) == ("HOMEN", "ZAK_AANVOEREN")


def test_main_fault_rejects_bag_once(ready, clock, backend):
    """FOUT sets bag_reject; after reset the bag machine feeds exactly one new bag."""
    main, bag = build_main_machine(clock), build_bag_machine(clock)
    cyc = Cycle(ready, [main, bag])
    for _ in range(80):
        cyc.step()
        clock.now += DT
    assert bag.current.name == "WACHT_OP_VULLING"
    ready.raise_fault("X", "test")
    cyc.step()
    backend.set_input(io("reset_btn"), True)
    cyc.step()
    assert bag.current.name == "ZAK_AANVOEREN"
    assert not ready.bag_reject
