"""Signaallamp. Rood zet devices.safe_off() zelf al aan bij een stop."""

from __future__ import annotations


def bezig(ctx) -> None:
    """Geel: de machine beweegt zonder dat er geproduceerd wordt (bijv. homen)."""
    ctx.devices.light.show(red=False, yellow=True, green=False)


def gereed(ctx) -> None:
    """Groen: klaar, wacht op de operator."""
    ctx.devices.light.show(red=False, yellow=False, green=True)


def produceren(ctx) -> None:
    """Groen + geel: aan het produceren."""
    ctx.devices.light.show(red=False, yellow=True, green=True)
