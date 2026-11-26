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
