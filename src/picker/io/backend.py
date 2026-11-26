"""I/O backends: the only place that talks to RevPiModIO.

``RevPiBackend`` works with the real RevPi and with the RevPi Commander
simulator (pass ``procimg`` and ``configrsc``). ``MemoryBackend`` is a plain
dict for unit tests: no physics, nothing moves by itself.
"""

from __future__ import annotations

import time
from typing import Callable, Iterable, Protocol


class IOBackend(Protocol):
    def names(self) -> set[str]: ...
    def read(self, name: str) -> bool: ...
    def write(self, name: str, value: bool) -> None: ...
    def run(self, step: Callable[[], None], cycletime_ms: int, cleanup: Callable[[], None] | None = None) -> None:
        """Call ``step`` every cycle until stopped; ``cleanup`` runs while outputs can still be written."""
        ...
    def stop(self) -> None: ...


class MemoryBackend:
    """In-memory I/O table for tests."""

    def __init__(self, names: Iterable[str]) -> None:
        self._values: dict[str, bool] = {n: False for n in names}
        self._running = False

    def names(self) -> set[str]:
        return set(self._values)

    def read(self, name: str) -> bool:
        return self._values[name]

    def write(self, name: str, value: bool) -> None:
        if name not in self._values:
            raise KeyError(name)
        self._values[name] = bool(value)

    def set_input(self, name: str, value: bool) -> None:
        """Test helper: what a sensor or button would do."""
        self.write(name, value)

    def run(self, step: Callable[[], None], cycletime_ms: int, cleanup: Callable[[], None] | None = None) -> None:
        self._running = True
        try:
            while self._running:
                step()
                time.sleep(cycletime_ms / 1000)
        finally:
            if cleanup:
                cleanup()

    def stop(self) -> None:
        self._running = False


class RevPiBackend:
    """RevPiModIO with autorefresh. Simulator when ``procimg``/``configrsc`` are given."""

    def __init__(self, procimg: str | None = None, configrsc: str | None = None) -> None:
        import revpimodio2  # lazy: tests and tools that don't need it never import it

        kwargs = {}
        if procimg:
            kwargs["procimg"] = procimg
        if configrsc:
            kwargs["configrsc"] = configrsc
        self._rpi = revpimodio2.RevPiModIO(autorefresh=True, **kwargs)

    def names(self) -> set[str]:
        return {io.name for io in self._rpi.io}

    def read(self, name: str) -> bool:
        return bool(self._rpi.io[name].value)

    def write(self, name: str, value: bool) -> None:
        self._rpi.io[name].value = bool(value)

    def run(self, step: Callable[[], None], cycletime_ms: int, cleanup: Callable[[], None] | None = None) -> None:
        # handlesignalend: on SIGINT/SIGTERM RevPiModIO runs cleanup, writes the
        # outputs one last time and ends the cycleloop.
        self._rpi.handlesignalend(cleanup)
        try:
            self._rpi.cycleloop(lambda ct: step(), cycletime=cycletime_ms)
        except BaseException:
            if cleanup:
                cleanup()
                self._rpi.writeprocimg()
            raise
        finally:
            self._rpi.exit()

    def stop(self) -> None:
        self._rpi.exit()
