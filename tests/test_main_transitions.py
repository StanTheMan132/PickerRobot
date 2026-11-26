import pytest
from conftest import io

from picker.states.main import build_main_machine

DT = 0.05


@pytest.fixture
def world(ctx, backend, vision):
    """A machine where every axis/sensor reports 'done' and vision sees exact counts."""
    for name in ("estop_ok", "endstop_x", "endstop_y", "axis_x_ready", "axis_y_ready", "z_up", "plate_level"):
        backend.set_input(io(name), True)
    for it in ctx.recipe.items:
        vision.count_for[it.vision_profile] = it.count
    ctx.bag_ready = True
    return ctx


@pytest.fixture
def sm(clock):
    return build_main_machine(clock)


def follow_plate(ctx):
    """Plate sensor follows the tilt output: tilted -> not level."""
    ctx.signals._backend.set_input(io("plate_level"), not ctx.signals.get_out("tilt"))


def tick(sm, ctx, clock, n=1):
    for _ in range(n):
        sm.tick(ctx)
        follow_plate(ctx)
        clock.now += DT


def run_until(sm, ctx, clock, state, max_ticks=1000, visited=None):
    for _ in range(max_ticks):
        if sm.current.name == state and sm._started:
            return
        tick(sm, ctx, clock)
        if visited is not None and (not visited or visited[-1] != sm.current.name):
            visited.append(sm.current.name)
    raise AssertionError(f"never reached {state}, stuck in {sm.current.name} (fault={ctx.fault})")


def press(sm, ctx, clock, cmd):
    setattr(ctx.cmd, cmd, True)
    tick(sm, ctx, clock)
    setattr(ctx.cmd, cmd, False)


def to_running(sm, ctx, clock):
    run_until(sm, ctx, clock, "GEREED")
    press(sm, ctx, clock, "start")
    assert sm.current.name == "BIJVOEREN"


def test_all_targets_valid():
    build_main_machine()


def test_happy_path_one_bag(sm, world, clock):
    visited = []
    to_running(sm, world, clock)
    run_until(sm, world, clock, "GEREED", visited=visited)
    assert visited.count("KIEPEN") == 3
    assert "OPPAKKEN" in visited and "NACONTROLE" in visited
    assert world.sets_done == 1
    assert world.bag_filled
    assert world.part_index == 0
    assert world.fault is None


def test_two_bags_run_straight_on(sm, world, clock):
    world.sets_total = 2
    visited = []
    to_running(sm, world, clock)
    run_until(sm, world, clock, "GEREED", visited=visited)
    assert visited.count("KIEPEN") == 6
    assert world.sets_done == 2


def test_surplus_goes_through_oppakken_and_nacontrole(sm, world, clock, vision):
    to_running(sm, world, clock)
    vision.next_count = 6  # first scan: 2 too many M8x40 bolts
    run_until(sm, world, clock, "OPPAKKEN")
    assert len(world.picklist) == 2
    run_until(sm, world, clock, "KIEPEN")
    assert world.h == 0


def test_surplus_after_two_recoveries_faults(sm, world, clock, vision):
    to_running(sm, world, clock)
    vision.count_for["M8x40_bolt"] = 6  # parts never get removed
    run_until(sm, world, clock, "FOUT")
    assert world.fault.code == "HERSTEL_MAX"


def test_recovery_rounds_counted(sm, world, clock, vision):
    to_running(sm, world, clock)
    vision.count_for["M8x40_bolt"] = 6
    visited = []
    run_until(sm, world, clock, "FOUT", visited=visited)
    assert visited.count("NACONTROLE") == 3  # h = 0, 1, 2


def test_shortage_goes_back_to_bijvoeren(sm, world, clock, vision):
    to_running(sm, world, clock)
    vision.next_count = 2
    run_until(sm, world, clock, "PICKLIJST")
    tick(sm, world, clock)
    assert sm.current.name == "BIJVOEREN"


def test_vision_timeout_faults(sm, world, clock, vision):
    vision.delay_s = 1000
    to_running(sm, world, clock)
    run_until(sm, world, clock, "FOUT")
    assert world.fault.code == "VISION_TIMEOUT"


def test_stale_request_id_faults_without_picklist(sm, world, clock, vision):
    to_running(sm, world, clock)
    vision.force_request_id = 999
    run_until(sm, world, clock, "FOUT")
    assert world.picklist == []
    assert world.fault.code == "VISION_REQUEST_MISMATCH"


@pytest.mark.parametrize("status", ["PARTIAL", "ERROR"])
def test_non_ok_status_faults(sm, world, clock, vision, status):
    to_running(sm, world, clock)
    vision.next_status = status
    run_until(sm, world, clock, "FOUT")
    assert world.fault.code == f"VISION_{status}"
    assert world.picklist == []


def test_kiepen_waits_for_bag_ready(sm, world, clock, backend):
    world.bag_ready = False
    to_running(sm, world, clock)
    run_until(sm, world, clock, "KIEPEN")
    tick(sm, world, clock, 20)
    assert sm.current.name == "KIEPEN"
    assert not backend.read(io("tilt"))
    world.bag_ready = True
    tick(sm, world, clock)
    assert backend.read(io("tilt"))


def test_estop_restarts_current_bag(sm, world, clock, backend):
    world.sets_total = 2
    world.sets_done = 1
    to_running(sm, world, clock)
    run_until(sm, world, clock, "KIEPEN")
    run_until(sm, world, clock, "VERSPREIDEN")  # second part type
    assert world.part_index == 1
    backend.set_input(io("estop_ok"), False)
    tick(sm, world, clock)
    assert sm.current.name == "NOODSTOP"
    on = [n for n in world.signals.outputs() if backend.read(io(n))]
    assert on == ["light_red"]
    assert (world.part_index, world.h, world.sets_done, world.bag_reject) == (0, 0, 1, True)
    press(sm, world, clock, "reset")
    assert sm.current.name == "NOODSTOP"  # contact still open
    backend.set_input(io("estop_ok"), True)
    press(sm, world, clock, "reset")
    assert sm.current.name == "HOMEN"


def test_stop_in_fout_does_nothing(sm, world, clock):
    to_running(sm, world, clock)
    world.raise_fault("X", "test")
    tick(sm, world, clock)
    assert sm.current.name == "FOUT"
    press(sm, world, clock, "stop")
    assert sm.current.name == "FOUT"
    press(sm, world, clock, "start")
    assert sm.current.name == "FOUT"


def test_estop_in_gestopt_goes_noodstop(sm, world, clock, backend):
    to_running(sm, world, clock)
    press(sm, world, clock, "stop")
    assert sm.current.name == "GESTOPT"
    backend.set_input(io("estop_ok"), False)
    tick(sm, world, clock)
    assert sm.current.name == "NOODSTOP"


def test_stop_then_start_rehomes(sm, world, clock):
    to_running(sm, world, clock)
    press(sm, world, clock, "stop")
    assert not world.bag_reject  # nothing tilted into the bag yet
    press(sm, world, clock, "start")
    assert sm.current.name == "HOMEN"


def test_fault_cleared_on_reset(sm, world, clock):
    to_running(sm, world, clock)
    world.raise_fault("X", "test")
    tick(sm, world, clock)
    press(sm, world, clock, "reset")
    assert sm.current.name == "HOMEN"
    assert world.fault is None


def test_vibrate_only_while_verspreiden(sm, world, clock, backend):
    to_running(sm, world, clock)
    run_until(sm, world, clock, "VERSPREIDEN")
    tick(sm, world, clock)
    assert backend.read(io("vibrate"))
    run_until(sm, world, clock, "UITDEMPEN")
    assert not backend.read(io("vibrate"))
