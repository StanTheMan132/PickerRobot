"""Machinecyclus (stm_machinecyclus): de hele cyclus met een eenvoudige nep-machine."""

import pytest
from conftest import io

from picker.cycle import Cycle
from picker.machinecyclus import build_machinecyclus
from picker.machinecyclus import instellingen as ins

DT = 0.05


def plant(backend):
    """Nep-machine: de sensoren volgen de uitgangen meteen."""
    z_down = backend.read(io("valve_z"))
    backend.set_input(io("z_down"), z_down)
    backend.set_input(io("z_up"), not z_down)
    backend.set_input(io("plate_level"), not backend.read(io("tilt")))
    for name in ("endstop_x", "endstop_y", "axis_x_ready", "axis_y_ready"):
        backend.set_input(io(name), True)


@pytest.fixture
def run(ctx, backend, clock, vision):
    backend.set_input(io("estop_ok"), True)
    vision.count_for = {it.vision_profile: it.count for it in ctx.recipe.items}
    sm = build_machinecyclus(clock)
    cyc = Cycle(ctx, [sm])
    seen = []

    def step(n=1):
        for _ in range(n):
            plant(backend)
            cyc.step()
            clock.now += DT
            if not seen or seen[-1] != sm.current.name:
                seen.append(sm.current.name)

    def press(btn):
        backend.set_input(io(btn), True)
        step()
        backend.set_input(io(btn), False)
        step()

    def until(state, max_s=60):
        for _ in range(int(max_s / DT)):
            if sm.current.name == state:
                return
            step()
        raise AssertionError(f"{state} niet bereikt, nu in {sm.current.name}")

    return sm, step, press, until, seen


def test_builds():
    build_machinecyclus()


def test_home_then_idle(run, backend):
    sm, step, press, until, seen = run
    until("IDLE")
    assert seen[:2] == ["NAAR_HOME", "IDLE"]
    assert backend.read(io("light_green"))


def test_full_order(run, ctx):
    sm, step, press, until, seen = run
    until("IDLE")
    press("start_btn")  # invoerRecept en okOfStartKnop: één druk
    assert seen[-3:] == ["IDLE", "RECEPT_INVOEREN", "NAAR_ONDERDEEL"]
    until("ORDER_BIJWERKEN", max_s=120)
    until("IDLE", max_s=120)

    n_items, n_bags = len(ctx.recipe.items), ctx.recipe.bags
    assert seen.count("VISION_TELLEN") == n_items * n_bags
    assert seen.count("ZAKJE_SEALEN") == n_bags
    assert ctx.cyclus.n == n_bags
    one_part = ["NAAR_ONDERDEEL", "ONDERDEEL_OPPAKKEN", "NAAR_TRILPLAAT", "ONDERDEEL_LOSLATEN",
                "TRILPLAAT_TRILLEN", "VISION_TELLEN", "TRILPLAAT_KANTELEN"]
    i = seen.index("NAAR_ONDERDEEL")
    assert seen[i:i + len(one_part)] == one_part


def test_wrong_count_picks_again(run, ctx, vision):
    sm, step, press, until, seen = run
    until("IDLE")
    press("start_btn")
    vision.next_count = 1  # eerste telling fout
    until("VISION_TELLEN")
    until("NAAR_ONDERDEEL")
    assert ctx.cyclus.i == 0 and ctx.cyclus.pogingen == 1
    until("TRILPLAAT_KANTELEN")
    assert ctx.cyclus.i == 0


def test_too_many_wrong_counts_stops(run, ctx, vision):
    sm, step, press, until, seen = run
    vision.count_for = {}  # ziet nooit iets
    until("IDLE")
    press("start_btn")
    until("GESTOPT", max_s=120)
    assert seen.count("VISION_TELLEN") == ins.MAX_POGINGEN


def test_invalid_recipe_stays_in_recept_invoeren(run, ctx, monkeypatch):
    sm, step, press, until, seen = run
    monkeypatch.setattr(ins, "BAK_POSITIES", {1: (0.0, 0.0)})  # bak 2 en 3 hebben geen positie
    until("IDLE")
    press("start_btn")
    assert sm.current.name == "RECEPT_INVOEREN"
    monkeypatch.setattr(ins, "BAK_POSITIES", {1: (0.0, 0.0), 2: (0.0, 0.0), 3: (0.0, 0.0)})
    step(5)
    assert sm.current.name == "RECEPT_INVOEREN"  # wacht op een nieuwe start
    press("start_btn")
    assert "NAAR_ONDERDEEL" in seen


@pytest.mark.parametrize("how", ["stop", "estop", "fault"])
def test_stop_estop_fault_from_production(run, ctx, backend, how):
    sm, step, press, until, seen = run
    until("IDLE")
    press("start_btn")
    until("TRILPLAAT_TRILLEN")
    if how == "stop":
        press("stop_btn")
    elif how == "estop":
        backend.set_input(io("estop_ok"), False)
        step()
    else:
        ctx.raise_fault("TEST", "test")
        step()
    assert sm.current.name == "GESTOPT"
    assert not backend.read(io("vibrate"))  # exit van trillen + safe_off
    assert backend.read(io("light_red"))
    assert ctx.recipe is None  # verwerp recept


def test_reset_refused_until_safe(run, ctx, backend):
    sm, step, press, until, seen = run
    until("IDLE")
    backend.set_input(io("estop_ok"), False)
    step()
    assert sm.current.name == "GESTOPT"
    press("reset_btn")
    assert sm.current.name == "GESTOPT"  # noodstop nog ingedrukt
    backend.set_input(io("estop_ok"), True)
    press("reset_btn")
    assert sm.current.name in ("NAAR_HOME", "IDLE")


def test_reset_refused_while_fault_cause_present(run, ctx, backend):
    sm, step, press, until, seen = run
    until("IDLE")
    flag = {"on": True}
    ctx.raise_fault("X", "test", active=lambda c: flag["on"])
    step()
    press("reset_btn")
    assert sm.current.name == "GESTOPT"
    flag["on"] = False
    press("reset_btn")
    assert ctx.fault is None
    until("IDLE")


def test_home_timeout_stops(run, backend, clock, ctx):
    sm, step, press, until, seen = run
    # Geen nep-machine: de assen komen nooit thuis.
    sm.tick(ctx)
    clock.now += ins.HOME_TIMEOUT + 1
    sm.tick(ctx)
    assert ctx.fault.code == "HOME_TIMEOUT"
    sm.tick(ctx)
    assert sm.current.name == "GESTOPT"
