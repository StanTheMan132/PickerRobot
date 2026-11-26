"""Flat state machine, ticked once per I/O cycle (like a PLC scan)."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Callable

from .state import State

log = logging.getLogger("picker.engine")


class TransitionError(Exception):
    """A state machine was wired wrong or a state returned a target it may not use."""


@dataclass(frozen=True)
class GlobalCheck:
    """A check the engine runs before the current state, every cycle.

    If ``condition(ctx)`` is true the machine goes to ``target``. Checks are
    given in priority order: the first one has the highest priority.
    """

    target: str
    condition: Callable[[Any], bool]


class StateMachine:
    """Runs one flat state machine.

    Every ``tick``:

    1. The global checks run in priority order. The first true check wins,
       unless the machine is already in that check's target state or in the
       target of a higher-priority check (a "safe state"). So stop can't pull
       the machine out of FOUT, and a fault can't skip the reset in NOODSTOP.
    2. Otherwise the current state's ``do`` runs.

    At most one transition happens per tick.
    """

    def __init__(
        self,
        name: str,
        states: list[State],
        initial: str,
        checks: list[GlobalCheck] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.name = name
        self._checks = list(checks or [])
        self._clock = clock
        self._states: dict[str, State] = {}
        for s in states:
            if s.name in self._states:
                raise TransitionError(f"{name}: duplicate state {s.name}")
            self._states[s.name] = s
        if initial not in self._states:
            raise TransitionError(f"{name}: unknown initial state {initial}")
        for s in states:
            unknown = set(s.targets) - self._states.keys()
            if unknown:
                raise TransitionError(f"{name}: {s.name} targets unknown states {sorted(unknown)}")
        for c in self._checks:
            if c.target not in self._states:
                raise TransitionError(f"{name}: global check targets unknown state {c.target}")
        self._check_rank = {}
        for i, c in enumerate(self._checks):
            self._check_rank.setdefault(c.target, i)
        self._current = self._states[initial]
        self._entered_at = 0.0
        self._started = False

    @property
    def current(self) -> State:
        return self._current

    @property
    def time_in_state(self) -> float:
        return self._clock() - self._entered_at

    def tick(self, ctx) -> None:
        if not self._started:
            self._started = True
            self._entered_at = self._clock()
            log.info("%s: start in %s", self.name, self._current.name)
            self._current.entry(ctx)
            return

        rank = self._check_rank.get(self._current.name)
        for i, check in enumerate(self._checks):
            if rank is not None and rank <= i:
                break
            if check.condition(ctx):
                self._switch(ctx, check.target, "global check")
                return

        nxt = self._current.do(ctx, self.time_in_state)
        if nxt is None:
            return
        if nxt not in self._current.targets:
            raise TransitionError(f"{self.name}: {self._current.name} -> {nxt} not allowed")
        self._switch(ctx, nxt, "do")

    def _switch(self, ctx, target: str, reason: str) -> None:
        old = self._current
        old.exit(ctx)
        self._current = self._states[target]
        self._entered_at = self._clock()
        log.info("%s: %s -> %s (%s)", self.name, old.name, target, reason)
        self._current.entry(ctx)
