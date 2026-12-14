import pytest
from conftest import ROOT, all_io_names, io

from picker.__main__ import build
from picker.io.backend import MemoryBackend

CONFIG = ROOT / "config" / "machine.toml"


def test_build_with_memory_backend():
    be = MemoryBackend(all_io_names())
    cycle, backend, ctx = build(CONFIG, backend=be)
    assert ctx.recipe.name == "example"
    for _ in range(3):
        cycle.step()
    assert backend is be
    assert ctx.recipe is None  # GESTOPT discards the recipe
    assert [m.name for m in cycle.machines] == ["machinecyclus"]
    # E-stop contact open in an all-False I/O table -> GESTOPT
    assert cycle.machines[0].current.name == "GESTOPT"
    assert be.read(io("light_red"))


def test_tcp_vision_not_implemented(tmp_path):
    cfg = tmp_path / "config"
    cfg.mkdir()
    (cfg / "machine.toml").write_text(CONFIG.read_text().replace('kind = "stub"', 'kind = "tcp"'))
    (cfg / "io_map.toml").write_text((ROOT / "config" / "io_map.toml").read_text())
    (cfg / "recipes").mkdir()
    (cfg / "recipes" / "example.json").write_text((ROOT / "config" / "recipes" / "example.json").read_text())
    with pytest.raises(NotImplementedError):
        build(cfg / "machine.toml", backend=MemoryBackend(all_io_names()))
