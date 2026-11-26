"""Entry point: ``python -m picker [config/machine.toml]``."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from .config import load_config
from .context import Context
from .cycle import Cycle
from .devices import REQUIRED_INPUTS, REQUIRED_OUTPUTS, Devices
from .io.backend import IOBackend, RevPiBackend
from .io.signals import Signals, load_io_map
from .log import setup_logging
from .recipes import load_recipe
from .states.bag import build_bag_machine
from .states.main import build_main_machine
from .vision import StubVisionClient

log = logging.getLogger("picker")

DEFAULT_CONFIG = Path("config") / "machine.toml"


def build(config_path: str | Path = DEFAULT_CONFIG, backend: IOBackend | None = None):
    """Wire everything together. Returns (cycle, backend, ctx)."""
    cfg = load_config(config_path)
    config_dir = Path(config_path).resolve().parent
    inputs, outputs = load_io_map(config_dir / "io_map.toml")
    recipe = load_recipe(config_dir / "recipes" / f"{cfg.run.recipe}.json")

    if cfg.vision.kind == "stub":
        vision = StubVisionClient()
    else:
        raise NotImplementedError("tcp vision client: later task")

    if backend is None:
        backend = RevPiBackend(cfg.procimg, cfg.configrsc)
    signals = Signals(backend, inputs, outputs)
    signals.require(REQUIRED_INPUTS, REQUIRED_OUTPUTS)
    devices = Devices.create(signals)
    ctx = Context(
        config=cfg,
        signals=signals,
        devices=devices,
        vision=vision,
        recipe=recipe,
        sets_total=cfg.run.sets,
    )
    cycle = Cycle(ctx, [build_main_machine(), build_bag_machine()])
    return cycle, backend, ctx


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    config_path = Path(argv[0]) if argv else DEFAULT_CONFIG
    cfg = load_config(config_path)
    setup_logging(cfg.log_level, cfg.root / "logs" / "picker.log" if cfg.mode == "revpi" else None)
    log.info("starting in %s mode, recipe %s, %d bag(s)", cfg.mode, cfg.run.recipe, cfg.run.sets)

    cycle, backend, ctx = build(config_path)
    try:
        backend.run(cycle.step, cfg.cycletime_ms, cleanup=ctx.devices.safe_off)
    except KeyboardInterrupt:
        pass
    log.info("stopped, outputs safe")


if __name__ == "__main__":
    main()
