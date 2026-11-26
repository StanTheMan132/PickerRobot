"""Vision module skeleton (RevPi side): idle, scanning, result or fault."""

import pytest

from picker.states.vision import build_vision

DT = 0.05


@pytest.fixture
def sm(clock):
    return build_vision(clock)


def tick(sm, ctx, clock, n=1):
    for _ in range(n):
        sm.tick(ctx)
        clock.now += DT


def test_builds():
    build_vision()


def test_idle_until_requested(sm, ctx, clock):
    tick(sm, ctx, clock, 5)
    assert sm.current.name == "VISION_WACHT"


def test_scan_request_gives_result(sm, ctx, clock, vision):
    vision.count_for["M8x40_bolt"] = 4
    tick(sm, ctx, clock)
    ctx.scan_request = "M8x40_bolt"
    tick(sm, ctx, clock)
    assert sm.current.name == "VISION_SCAN"
    assert ctx.scan_request is None
    tick(sm, ctx, clock, 5)
    assert sm.current.name == "VISION_WACHT"
    assert ctx.last_scan.counts == {"M8x40_bolt": 4}


def test_timeout_faults(sm, ctx, clock, vision):
    vision.delay_s = 1000
    tick(sm, ctx, clock)
    ctx.scan_request = "M8_nut"
    tick(sm, ctx, clock, 200)
    assert ctx.fault.code == "VISION_TIMEOUT"
    assert ctx.last_scan is None


def test_stale_request_id_faults(sm, ctx, clock, vision):
    tick(sm, ctx, clock)
    vision.force_request_id = 999
    ctx.scan_request = "M8_nut"
    tick(sm, ctx, clock, 5)
    assert ctx.fault.code == "VISION_REQUEST_MISMATCH"
    assert ctx.last_scan is None


@pytest.mark.parametrize("status", ["PARTIAL", "ERROR"])
def test_non_ok_status_faults(sm, ctx, clock, vision, status):
    tick(sm, ctx, clock)
    vision.next_status = status
    ctx.scan_request = "M8_nut"
    tick(sm, ctx, clock, 5)
    assert ctx.fault.code == f"VISION_{status}"


def test_fault_aborts_scan(sm, ctx, clock, vision):
    vision.delay_s = 1000
    tick(sm, ctx, clock)
    ctx.scan_request = "M8_nut"
    tick(sm, ctx, clock)
    ctx.raise_fault("X", "elsewhere")
    tick(sm, ctx, clock)
    assert sm.current.name == "VISION_WACHT"
