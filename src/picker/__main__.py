"""Entry point: ``python -m picker [config/machine.toml]``."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from .config import load_config
from .context import Context
from .cycle import Cycle
from .devices import REQUIRED_INPUTS, REQUIRED_OUTPUTS, Devices
from .hmi import Registerbank
from .hmi.modbus_server import start_server
from .io.backend import IOBackend, RevPiBackend
from .io.signals import Signals, load_io_map
from .log import setup_logging
from .machinecyclus import build_machinecyclus
from .machinecyclus import instellingen as machine_ins
from .recipes import load_recipe, recipe_path
from .vision import StubVisionClient

log = logging.getLogger("picker")

DEFAULT_CONFIG = Path("config") / "machine.toml"


def build(config_path: str | Path = DEFAULT_CONFIG, backend: IOBackend | None = None):
    """Wire everything together. Returns (cycle, backend, ctx)."""
    cfg = load_config(config_path)
    inputs, outputs = load_io_map(cfg.config_dir / "io_map.toml")
    # Read once at startup, so a broken recipe shows up straight away.
    # RECEPT_INVOEREN reads it again when the operator presses start.
    recipe = load_recipe(recipe_path(cfg))

    if cfg.vision.kind == "stub":
        vision = StubVisionClient()
    else:
        raise NotImplementedError("tcp vision client: later task")

    if backend is None:
        backend = RevPiBackend(cfg.procimg, cfg.configrsc)
    signals = Signals(backend, inputs, outputs)
    signals.require(REQUIRED_INPUTS, REQUIRED_OUTPUTS)
    devices = Devices.create(
        signals,
        x_forward_is_dir_high=machine_ins.X_HEEN_IS_DIR_AAN,
        y_forward_is_dir_high=machine_ins.Y_HEEN_IS_DIR_AAN,
        driver_on_when_enable_high=machine_ins.DRIVER_AAN_ALS_ENABLE_AAN,
    )
    ctx = Context(
        config=cfg,
        signals=signals,
        devices=devices,
        vision=vision,
        recipe=recipe,
        hmi=Registerbank() if cfg.hmi.enabled else None,
    )
    if cfg.vision.kind == "stub":
        # Simulation: the stub "sees" exactly what the current recipe asks for.
        vision.count_for = _ExpectedCounts(ctx)
    cycle = Cycle(ctx, [build_machinecyclus()])
    return cycle, backend, ctx


class _ExpectedCounts:
    """For the stub vision: count of a profile = what ctx.recipe asks for (also an HMI recipe)."""

    def __init__(self, ctx: Context) -> None:
        self.ctx = ctx

    def get(self, profile: str, default: int = 0) -> int:
        items = self.ctx.recipe.items if self.ctx.recipe else ()
        return next((it.count for it in items if it.vision_profile == profile), default)


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    config_path = Path(argv[0]) if argv else DEFAULT_CONFIG
    cfg = load_config(config_path)
    setup_logging(cfg.log_level, cfg.root / "logs" / "picker.log" if cfg.mode == "revpi" else None)
    log.info("starting in %s mode, recipe %s", cfg.mode, cfg.run.recipe)

    cycle, backend, ctx = build(config_path)
    server = start_server(ctx.hmi, cfg.hmi.host, cfg.hmi.port) if ctx.hmi is not None else None
    try:
        backend.run(cycle.step, cfg.cycletime_ms, cleanup=ctx.devices.safe_off)
    except KeyboardInterrupt:
        pass
    finally:
        if server:
            server.shutdown()
    log.info("stopped, outputs safe")


if __name__ == "__main__":
    main()
