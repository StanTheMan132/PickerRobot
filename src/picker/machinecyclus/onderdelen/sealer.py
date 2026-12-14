"""Sealmachine: maakt het zakje met de onderdelen dicht."""

from __future__ import annotations


def seal_aan(ctx) -> None:
    # TODO: zakje aanvoeren/openblazen (ctx.devices.bagger.feed / blow) en de verwarming regelen
    ctx.devices.bagger.seal(True)


def seal_uit(ctx) -> None:
    ctx.devices.bagger.seal(False)
