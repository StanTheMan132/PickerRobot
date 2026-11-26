from conftest import io

from picker.cycle import Cycle
from picker.states.checks import BAG_CHECKS, MACHINE_CHECKS, VISION_CHECKS, estop_active


def test_held_button_gives_one_command(ctx, backend):
    cyc = Cycle(ctx, [])
    backend.set_input(io("start_btn"), True)
    cyc.step()
    assert ctx.cmd.start
    cyc.step()
    assert not ctx.cmd.start
    cyc.step()
    assert not ctx.cmd.start


def test_release_and_press_again_gives_second_command(ctx, backend):
    cyc = Cycle(ctx, [])
    backend.set_input(io("reset_btn"), True)
    cyc.step()
    backend.set_input(io("reset_btn"), False)
    cyc.step()
    assert not ctx.cmd.reset
    backend.set_input(io("reset_btn"), True)
    cyc.step()
    assert ctx.cmd.reset


def test_axis_fault_input_raises_fault(ctx, backend):
    backend.set_input(io("axis_fault"), True)
    Cycle(ctx, []).step()
    assert ctx.fault.code == "AXIS_FAULT"


def test_machines_ticked_in_order(ctx):
    order = []

    class M:
        def __init__(self, n):
            self.n = n

        def tick(self, c):
            order.append(self.n)

    Cycle(ctx, [M("main"), M("bag")]).step()
    assert order == ["main", "bag"]


def test_estop_active_when_contact_open(ctx, backend):
    assert estop_active(ctx)
    backend.set_input(io("estop_ok"), True)
    assert not estop_active(ctx)


def test_check_priority_order():
    assert [c.target for c in MACHINE_CHECKS] == ["NOODSTOP", "FOUT"]
    assert [c.target for c in BAG_CHECKS] == ["ZAK_NOODSTOP", "ZAK_FOUT"]
    assert [c.target for c in VISION_CHECKS] == ["VISION_WACHT"]
