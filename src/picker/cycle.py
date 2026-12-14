"""One I/O cycle: read operator commands (buttons and HMI), tick the state machine(s), write HMI status."""

from __future__ import annotations

from .context import Commands
from .hmi.koppeling import lees_commandos, schrijf_status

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

        if self.ctx.hmi is not None:
            lees_commandos(self.ctx)

        for m in self.machines:
            m.tick(self.ctx)
        self.ctx.devices.tick()  # stepper pulses

        if self.ctx.hmi is not None and self.machines:
            schrijf_status(self.ctx, self.machines[0].current.name)
