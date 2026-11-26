"""One I/O cycle: read operator commands, then tick every state machine."""

from __future__ import annotations

from .context import Commands

BUTTONS = {"start": "start_btn", "stop": "stop_btn", "reset": "reset_btn"}


class Cycle:
    def __init__(self, ctx, machines: list) -> None:
        self.ctx = ctx
        self.machines = list(machines)
        self._prev = {cmd: False for cmd in BUTTONS}

    def step(self) -> None:
        sig = self.ctx.signals
        now = {cmd: sig.inp(btn) for cmd, btn in BUTTONS.items()}
        # rising edge only: a held button gives one command
        self.ctx.cmd = Commands(**{cmd: now[cmd] and not self._prev[cmd] for cmd in BUTTONS})
        self._prev = now

        if sig.inp("axis_fault") and self.ctx.fault is None:
            self.ctx.raise_fault(
                "AXIS_FAULT", "stepper driver reports a fault", active=lambda c: c.signals.inp("axis_fault")
            )

        for m in self.machines:
            m.tick(self.ctx)
