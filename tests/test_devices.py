from conftest import io


def test_safe_off_clears_every_output_and_shows_red(ctx, backend):
    for name in ctx.signals.outputs():
        ctx.signals.out(name, True)
    ctx.devices.safe_off()
    on = [n for n in ctx.signals.outputs() if backend.read(io(n))]
    assert on == ["light_red"]


def test_gantry_homed_needs_both_axes(ctx, backend):
    # X is a stepper (in io_map): homed after homing to its endstop.
    # Y is not wired yet: only its endstop input counts.
    g = ctx.devices.gantry
    assert g.x is not None and g.y is None
    backend.set_input(io("endstop_x"), True)
    backend.set_input(io("endstop_y"), True)
    assert not g.is_homed()  # X not homed yet
    g.home()
    ctx.devices.tick()
    assert g.is_homed()
    backend.set_input(io("endstop_y"), False)
    assert not g.is_homed()


def test_gantry_done_needs_both_axes_ready(ctx, backend):
    backend.set_input(io("axis_x_ready"), True)
    assert not ctx.devices.gantry.is_done()
    backend.set_input(io("axis_y_ready"), True)
    assert ctx.devices.gantry.is_done()


def test_plate_vibrate_drives_output(ctx, backend):
    ctx.devices.plate.vibrate(True)
    assert backend.read(io("vibrate"))
    ctx.devices.plate.vibrate(False)
    assert not backend.read(io("vibrate"))


def test_zaxis_down_opens_valve(ctx, backend):
    ctx.devices.zaxis.down()
    assert backend.read(io("valve_z"))
    ctx.devices.zaxis.up()
    assert not backend.read(io("valve_z"))


def test_stacklight_show(ctx, backend):
    ctx.devices.light.show(red=False, yellow=True, green=True)
    assert [backend.read(io(n)) for n in ("light_red", "light_yellow", "light_green")] == [False, True, True]
