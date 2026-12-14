"""Machine configuration from config/machine.toml."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class VisionConfig:
    kind: str
    host: str
    port: int
    timeout_s: float


@dataclass(frozen=True)
class HmiConfig:
    enabled: bool
    host: str
    port: int


@dataclass(frozen=True)
class RunConfig:
    recipe: str


@dataclass(frozen=True)
class MachineConfig:
    mode: str
    procimg: str | None
    configrsc: str | None
    cycletime_ms: int
    log_level: str
    vision: VisionConfig
    hmi: HmiConfig
    run: RunConfig
    root: Path
    config_dir: Path  # folder that holds machine.toml, io_map.toml and recipes/


def load_config(path: str | Path) -> MachineConfig:
    """Load and check machine.toml. Relative paths resolve against the repo root
    (the parent of the folder that holds the config file)."""
    path = Path(path).resolve()
    root = path.parent.parent
    with open(path, "rb") as f:
        d = tomllib.load(f)

    mode = d.get("mode")
    if mode not in ("sim", "revpi"):
        raise ConfigError(f"{path}: mode must be 'sim' or 'revpi', got {mode!r}")
    v = d.get("vision", {})
    if v.get("kind") not in ("stub", "tcp"):
        raise ConfigError(f"{path}: vision.kind must be 'stub' or 'tcp', got {v.get('kind')!r}")
    r = d.get("run", {})
    h = d.get("hmi", {})

    def resolve(p: str | None) -> str | None:
        if mode != "sim" or not p:
            return None
        return str((root / p).resolve())

    return MachineConfig(
        mode=mode,
        procimg=resolve(d.get("procimg")),
        configrsc=resolve(d.get("configrsc")),
        cycletime_ms=int(d.get("cycletime_ms", 50)),
        log_level=str(d.get("log_level", "INFO")),
        vision=VisionConfig(
            kind=v["kind"],
            host=str(v.get("host", "")),
            port=int(v.get("port", 0)),
            timeout_s=float(v.get("timeout_s", 5.0)),
        ),
        hmi=HmiConfig(
            enabled=bool(h.get("enabled", False)),
            host=str(h.get("host", "0.0.0.0")),
            port=int(h.get("port", 502)),
        ),
        run=RunConfig(recipe=str(r.get("recipe", "example"))),
        root=root,
        config_dir=path.parent,
    )
