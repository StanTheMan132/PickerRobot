"""Base class for one state of a flat state machine."""

from __future__ import annotations


class State:
    """One state. Subclass it and override what you need.

    - ``entry`` runs once when the machine enters the state.
    - ``do`` runs every cycle while the state is active. ``t`` is the number of
      seconds spent in this state. Return the name of the next state, or None
      to stay. The name must be in ``targets``.
    - ``exit`` runs once when the machine leaves the state.

    None of these may block: no sleeps, no waiting loops, no blocking I/O.
    """

    name: str = ""
    targets: frozenset[str] = frozenset()

    def entry(self, ctx) -> None:
        pass

    def do(self, ctx, t: float) -> str | None:
        return None

    def exit(self, ctx) -> None:
        pass

    def __repr__(self) -> str:
        return f"<State {self.name}>"


class FunctionState(State):
    """A state built from plain functions instead of a subclass.

        FunctionState("IDLE", {"RECEPT_INVOEREN"}, do=do_idle, entry=entry_idle)

    ``entry(ctx)``, ``do(ctx, t)`` and ``exit(ctx)`` work as in ``State``.
    """

    def __init__(self, name, targets, do=None, entry=None, exit=None) -> None:
        self.name = name
        self.targets = frozenset(targets)
        self._do = do
        self._entry = entry
        self._exit = exit

    def entry(self, ctx) -> None:
        if self._entry:
            self._entry(ctx)

    def do(self, ctx, t: float) -> str | None:
        return self._do(ctx, t) if self._do else None

    def exit(self, ctx) -> None:
        if self._exit:
            self._exit(ctx)
