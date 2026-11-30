import os
import runpy
import sys

from conftest import ROOT

from picker.config import load_config


def test_revpi_config_uses_real_hardware():
    cfg = load_config(ROOT / "config" / "machine.revpi.toml")
    assert cfg.mode == "revpi"
    assert cfg.procimg is None and cfg.configrsc is None
    assert cfg.cycletime_ms == 50


def test_start_script_runs_main_from_its_own_folder(monkeypatch, tmp_path):
    """RevPiPyLoad may start the script from another working directory."""
    calls = []
    import picker.__main__ as entry

    monkeypatch.setattr(entry, "main", lambda argv=None: calls.append((os.getcwd(), argv)))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["start_picker.py", "config/machine.revpi.toml"])
    runpy.run_path(str(ROOT / "start_picker.py"), run_name="__main__")
    assert calls == [(str(ROOT), ["config/machine.revpi.toml"])]


def test_start_script_defaults_to_revpi_config(monkeypatch):
    calls = []
    import picker.__main__ as entry

    monkeypatch.setattr(entry, "main", lambda argv=None: calls.append(argv))
    monkeypatch.setattr(sys, "argv", ["start_picker.py"])
    runpy.run_path(str(ROOT / "start_picker.py"), run_name="__main__")
    assert calls == [["config/machine.revpi.toml"]]
