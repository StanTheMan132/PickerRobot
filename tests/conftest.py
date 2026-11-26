from pathlib import Path

import pytest

from picker.config import load_config
from picker.context import Context
from picker.devices import Devices
from picker.io.backend import MemoryBackend
from picker.io.signals import Signals, load_io_map
from picker.recipes import load_recipe
from picker.vision import StubVisionClient

ROOT = Path(__file__).resolve().parent.parent
INPUTS, OUTPUTS = load_io_map(ROOT / "config" / "io_map.toml")


def io(logical: str) -> str:
    """piCtory name of a logical input or output from the repo io_map."""
    return INPUTS.get(logical) or OUTPUTS[logical]


def all_io_names() -> list[str]:
    return [*INPUTS.values(), *OUTPUTS.values()]


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def backend():
    return MemoryBackend(all_io_names())


@pytest.fixture
def vision(clock):
    return StubVisionClient(clock, delay_s=0.1)


@pytest.fixture
def ctx(backend, vision):
    cfg = load_config(ROOT / "config" / "machine.toml")
    signals = Signals(backend, INPUTS, OUTPUTS)
    recipe = load_recipe(ROOT / "config" / "recipes" / "example.json")
    return Context(
        config=cfg,
        signals=signals,
        devices=Devices.create(signals),
        vision=vision,
        recipe=recipe,
        sets_total=cfg.run.sets,
    )
