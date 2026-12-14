"""Trilplaat: trilt om de onderdelen te verspreiden en kantelt ze in de sealmachine."""

from __future__ import annotations


def trillen_aan(ctx) -> None:
    ctx.devices.plate.vibrate(True)


def trillen_uit(ctx) -> None:
    ctx.devices.plate.vibrate(False)


def kantelen(ctx) -> None:
    """Kantel de plaat naar de sealmachine."""
    ctx.devices.plate.tilt(True)


def terugkantelen(ctx) -> None:
    ctx.devices.plate.tilt(False)


def is_vlak(ctx) -> bool:
    return ctx.devices.plate.is_level()
