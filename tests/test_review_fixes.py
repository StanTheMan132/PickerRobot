"""Tests for the final-review findings (stop/fault/bag hand-off edge cases)."""

import pytest
from conftest import INPUTS, OUTPUTS, io

from picker.cycle import Cycle
from picker.io.backend import MemoryBackend
from picker.io.signals import IOMapError, Signals
from picker.states.bag import build_bag_machine
from picker.states.main import build_main_machine

DT = 0.05


@pytest.fixture
def world(ctx, backend, vision):
    for name in ("estop_ok", "endstop_x", "endstop_y", "axis_x_ready", "axis_y_ready",
                 "z_up", "plate_level", "bag_present"):
        backend.set_input(io(name), True)
    for it in ctx.recipe.items:
        vision.count_for[it.vision_profile] = it.count
    return ctx


def machines(ctx, clock, bag_first=False):
    main, bag = build_main_machine(clock), build_bag_machine(clock)
    order = [bag, main] if bag_first else [main, bag]
    return main, bag, Cycle(ctx, order)


def step(cyc, ctx, clock, n=1):
    for _ in range(n):
        cyc.step()
        ctx.signals._backend.set_input(io("plate_level"), not ctx.signals.get_out("tilt"))
        clock.now += DT


def press(cyc, ctx, clock, btn):
    ctx.signals._backend.set_input(io(btn), True)
    step(cyc, ctx, clock)
    ctx.signals._backend.set_input(io(btn), False)
    step(cyc, ctx, clock)


def until(cyc, ctx, clock, sm, state, max_steps=2000):
    for _ in range(max_steps):
        if sm.current.name == state:
            return
        step(cyc, ctx, clock)
    raise AssertionError(f"{sm.name} never reached {state}, in {sm.current.name}, fault={ctx.fault}")


# Critical 1 / Important 5 -------------------------------------------------------


def test_stop_while_bag_feeding_does_not_deadlock(world, clock, backend):
    backend.set_input(io("bag_present"), False)
    main, bag, cyc = machines(world, clock)
    step(cyc, world, clock, 3)
    assert bag.current.name == "ZAK_AANVOEREN"
    press(cyc, world, clock, "stop_btn")
    assert main.current.name == "GESTOPT"
    assert backend.read(io("bag_feed"))  # bag module keeps feeding
    backend.set_input(io("bag_present"), True)
    press(cyc, world, clock, "start_btn")
    until(cyc, world, clock, main, "GEREED")
    press(cyc, world, clock, "start_btn")
    until(cyc, world, clock, main, "GEREED")
    assert world.sets_done == 1


def test_stop_without_parts_in_bag_keeps_bag(world, clock):
    main, bag, cyc = machines(world, clock)
    until(cyc, world, clock, bag, "WACHT_OP_VULLING")
    until(cyc, world, clock, main, "GEREED")
    press(cyc, world, clock, "stop_btn")
    assert not world.bag_reject
    assert bag.current.name == "WACHT_OP_VULLING"


def test_stop_with_parts_in_bag_rejects_it(world, clock):
    world.sets_total = 1
    main, bag, cyc = machines(world, clock)
    until(cyc, world, clock, main, "GEREED")
    press(cyc, world, clock, "start_btn")
    until(cyc, world, clock, main, "KIEPEN")
    until(cyc, world, clock, main, "BIJVOEREN")  # first part type tilted in
    press(cyc, world, clock, "stop_btn")
    until(cyc, world, clock, bag, "ZAK_OPENEN")  # new bag
    assert not world.bag_reject


def test_stop_during_sealing_lets_seal_finish(world, clock, backend):
    main, bag, cyc = machines(world, clock)
    until(cyc, world, clock, main, "GEREED")
    press(cyc, world, clock, "start_btn")
    until(cyc, world, clock, bag, "SEALEN")
    press(cyc, world, clock, "stop_btn")
    assert bag.current.name == "SEALEN"
    assert backend.read(io("valve_seal"))


# Important 2: KIEPEN sequencing ------------------------------------------------


def test_kiepen_waits_for_plate_to_tilt_and_return(world, clock, backend):
    world.bag_ready = True
    sm = build_main_machine(clock)
    seen = []
    for _ in range(2000):
        world.cmd.start = sm.current.name == "GEREED"
        sm.tick(world)
        clock.now += DT
        if sm.current.name == "KIEPEN":
            break
    world.cmd.start = False
    assert sm.current.name == "KIEPEN"
    # plate sensor stuck level: the tilt never happens -> fault, not "delivered"
    for _ in range(400):
        sm.tick(world)
        clock.now += DT
        seen.append(world.part_index)
    assert world.fault is not None and world.fault.code == "KIEP_TIMEOUT"
    assert set(seen) == {0}


# Important 3: reset with fault cause still present ------------------------------


def test_reset_ignored_while_axis_fault_present(world, clock, backend):
    main, bag, cyc = machines(world, clock)
    until(cyc, world, clock, main, "GEREED")
    backend.set_input(io("axis_fault"), True)
    step(cyc, world, clock, 2)
    assert main.current.name == "FOUT"
    backend.set_input(io("reset_btn"), True)
    step(cyc, world, clock)  # the reset cycle itself
    assert (main.current.name, bag.current.name) == ("FOUT", "ZAK_FOUT")
    assert not backend.read(io("axis_home")) and not backend.read(io("bag_feed"))
    backend.set_input(io("reset_btn"), False)
    step(cyc, world, clock)
    backend.set_input(io("axis_fault"), False)
    press(cyc, world, clock, "reset_btn")
    assert main.current.name in ("HOMEN", "GEREED")


def test_estop_reset_with_fault_goes_to_fout(world, clock, backend):
    main, bag, cyc = machines(world, clock)
    until(cyc, world, clock, main, "GEREED")
    backend.set_input(io("estop_ok"), False)
    step(cyc, world, clock)
    world.raise_fault("X", "during estop")
    backend.set_input(io("estop_ok"), True)
    backend.set_input(io("reset_btn"), True)
    step(cyc, world, clock)  # the reset cycle itself: must not pass through HOMEN
    assert (main.current.name, bag.current.name) == ("FOUT", "ZAK_FOUT")


# Important 4: tick order --------------------------------------------------------


def test_fault_reset_works_with_bag_ticked_first(world, clock):
    main, bag, cyc = machines(world, clock, bag_first=True)
    step(cyc, world, clock, 3)
    world.raise_fault("X", "test")
    step(cyc, world, clock)
    press(cyc, world, clock, "reset_btn")
    assert main.current.name != "FOUT"
    assert bag.current.name != "ZAK_FOUT"


# Important 6: logical names -----------------------------------------------------


def test_require_lists_missing_logical_names():
    be = MemoryBackend([*INPUTS.values(), *OUTPUTS.values()])
    sig = Signals(be, {k: v for k, v in INPUTS.items() if k != "plate_level"}, OUTPUTS)
    with pytest.raises(IOMapError) as e:
        sig.require(["plate_level", "estop_ok", "nope_in"], ["tilt", "nope_out"])
    msg = str(e.value)
    assert "plate_level" in msg and "nope_in" in msg and "nope_out" in msg
    assert "estop_ok" not in msg


def test_repo_io_map_has_every_required_name(ctx):
    from picker.devices import REQUIRED_INPUTS, REQUIRED_OUTPUTS

    ctx.signals.require(REQUIRED_INPUTS, REQUIRED_OUTPUTS)


# Minor 1 (upgraded): empty bin --------------------------------------------------


def test_empty_bin_faults_instead_of_looping(world, clock, vision):
    vision.count_for.clear()  # vision always sees 0 parts
    main, bag, cyc = machines(world, clock)
    until(cyc, world, clock, main, "GEREED")
    press(cyc, world, clock, "start_btn")
    until(cyc, world, clock, main, "FOUT")
    assert world.fault.code == "TEKORT_MAX"
