from picker.context import abort_current_bag


def test_item_is_current_part_type(ctx):
    ctx.part_index = 1
    assert ctx.item.part_type == "M8_nut"


def test_abort_current_bag_keeps_sets_done(ctx):
    ctx.sets_done, ctx.part_index, ctx.h = 2, 1, 1
    ctx.picklist = ["x"]
    ctx.request_id = 7
    ctx.bag_has_parts = True
    abort_current_bag(ctx)
    assert (ctx.sets_done, ctx.part_index, ctx.h, ctx.bag_reject) == (2, 0, 0, True)
    assert ctx.picklist == [] and ctx.request_id is None and ctx.last_scan is None


def test_abort_keeps_empty_bag(ctx):
    abort_current_bag(ctx)
    assert not ctx.bag_reject


def test_raise_fault_keeps_first(ctx):
    ctx.raise_fault("A", "first")
    ctx.raise_fault("B", "second")
    assert ctx.fault.code == "A"
