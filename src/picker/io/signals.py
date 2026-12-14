"""Named signals: state and device code uses logical names, never piCtory names."""

from __future__ import annotations

import tomllib
from pathlib import Path

from .backend import IOBackend


class IOMapError(Exception):
    """The I/O map doesn't match the piCtory configuration."""


def load_io_map(path: str | Path) -> tuple[dict[str, str], dict[str, str]]:
    """Return (inputs, outputs), each mapping logical name -> piCtory I/O name."""
    with open(path, "rb") as f:
        data = tomllib.load(f)
    return dict(data.get("inputs", {})), dict(data.get("outputs", {}))


class Signals:
    def __init__(self, backend: IOBackend, inputs: dict[str, str], outputs: dict[str, str]) -> None:
        available = backend.names()
        missing = sorted(n for n in [*inputs.values(), *outputs.values()] if n not in available)
        if missing:
            raise IOMapError(f"I/O names missing from the piCtory config: {', '.join(missing)}")
        self._backend = backend
        self._inputs = dict(inputs)
        self._outputs = dict(outputs)

    def require(self, inputs, outputs) -> None:
        """Fail with one error listing every required logical name that is not mapped."""
        missing = [f"input '{n}'" for n in inputs if n not in self._inputs]
        missing += [f"output '{n}'" for n in outputs if n not in self._outputs]
        if missing:
            raise IOMapError(f"io_map is missing logical names: {', '.join(missing)}")

    def inp(self, name: str) -> bool:
        return self._backend.read(self._inputs[name])

    def out(self, name: str, value: bool) -> None:
        self._backend.write(self._outputs[name], value)

    def get_out(self, name: str) -> bool:
        """Current value of an output (what we last wrote)."""
        return self._backend.read(self._outputs[name])

    def has_output(self, name: str) -> bool:
        """True if this logical output is in the io_map (optional outputs, e.g. the Y stepper)."""
        return name in self._outputs

    def outputs(self) -> list[str]:
        return list(self._outputs)
