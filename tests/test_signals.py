import pytest

from picker.io.backend import MemoryBackend
from picker.io.signals import IOMapError, Signals, load_io_map


def make(inputs=None, outputs=None):
    inputs = inputs or {"start_btn": "I_2"}
    outputs = outputs or {"vibrate": "O_2"}
    be = MemoryBackend(list(inputs.values()) + list(outputs.values()))
    return be, Signals(be, inputs, outputs)


def test_inp_reads_mapped_backend_name():
    be, sig = make()
    be.set_input("I_2", True)
    assert sig.inp("start_btn") is True


def test_out_writes_mapped_backend_name():
    be, sig = make()
    sig.out("vibrate", True)
    assert be.read("O_2") is True


def test_missing_names_listed_all_at_once():
    be = MemoryBackend(["I_1"])
    with pytest.raises(IOMapError) as e:
        Signals(be, {"a": "I_1", "b": "I_9"}, {"c": "O_7"})
    assert "I_9" in str(e.value) and "O_7" in str(e.value)


def test_unknown_logical_name_raises_keyerror():
    be, sig = make()
    with pytest.raises(KeyError):
        sig.inp("nope")
    with pytest.raises(KeyError):
        sig.out("nope", True)


def test_outputs_lists_logical_names():
    be, sig = make()
    assert sig.outputs() == ["vibrate"]


def test_repo_io_map_loads():
    inputs, outputs = load_io_map("config/io_map.toml")
    assert len(inputs) == 13
    assert len(outputs) == 11
    assert inputs["estop_ok"] == "I_1"


def test_backend_run_calls_cleanup_before_returning():
    be = MemoryBackend(["O_1"])
    calls = []

    def step():
        be.write("O_1", True)
        be.stop()

    be.run(step, 1, cleanup=lambda: (calls.append("cleanup"), be.write("O_1", False)))
    assert calls == ["cleanup"]
    assert be.read("O_1") is False
