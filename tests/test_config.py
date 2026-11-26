import pytest

from picker.config import ConfigError, load_config

GOOD = """
mode = "sim"
procimg = "pictory/sim.img"
configrsc = "pictory/sim.rsc"
cycletime_ms = 50
log_level = "INFO"
[vision]
kind = "stub"
host = "h"
port = 1
timeout_s = 5.0
[run]
recipe = "example"
sets = 1
"""


def write(tmp_path, text):
    d = tmp_path / "config"
    d.mkdir()
    p = d / "machine.toml"
    p.write_text(text)
    return p


def test_repo_machine_config_loads():
    cfg = load_config("config/machine.toml")
    assert cfg.mode == "sim"
    assert cfg.cycletime_ms == 50
    assert cfg.run.sets >= 1
    assert cfg.vision.kind == "stub"


def test_paths_resolve_against_repo_root(tmp_path):
    cfg = load_config(write(tmp_path, GOOD))
    assert cfg.procimg == str(tmp_path / "pictory" / "sim.img")


def test_bad_mode_raises(tmp_path):
    with pytest.raises(ConfigError, match="mode"):
        load_config(write(tmp_path, GOOD.replace('mode = "sim"', 'mode = "plc"')))


def test_bad_vision_kind_raises(tmp_path):
    with pytest.raises(ConfigError, match="kind"):
        load_config(write(tmp_path, GOOD.replace('kind = "stub"', 'kind = "x"')))


def test_sets_zero_raises(tmp_path):
    with pytest.raises(ConfigError, match="sets"):
        load_config(write(tmp_path, GOOD.replace("sets = 1", "sets = 0")))


def test_revpi_mode_ignores_sim_paths(tmp_path):
    cfg = load_config(write(tmp_path, GOOD.replace('mode = "sim"', 'mode = "revpi"')))
    assert cfg.procimg is None and cfg.configrsc is None
