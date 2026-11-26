def test_raise_fault_keeps_first(ctx):
    ctx.raise_fault("A", "first")
    ctx.raise_fault("B", "second")
    assert ctx.fault.code == "A"


def test_fault_still_active_uses_cause(ctx):
    flag = {"on": True}
    ctx.raise_fault("A", "x", active=lambda c: flag["on"])
    assert ctx.fault.still_active(ctx)
    flag["on"] = False
    assert not ctx.fault.still_active(ctx)
