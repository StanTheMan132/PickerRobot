"""Grijper: pneumatische Z-as (Festo DSNU) met een elektromagneet eraan."""

from __future__ import annotations


def lucht_aan(ctx) -> None:
    """Main klep open: lucht op het ventielblok. Nodig voordat de Z-as kan bewegen."""
    ctx.devices.zaxis.air(True)


def omlaag(ctx) -> None:
    ctx.devices.zaxis.down()


def omhoog(ctx) -> None:
    ctx.devices.zaxis.up()


def is_onder(ctx) -> bool:
    return ctx.devices.zaxis.is_down()


def is_boven(ctx) -> bool:
    return ctx.devices.zaxis.is_up()


def magneet_aan(ctx, kracht_pct: int = 100) -> None:
    """kracht_pct: magneetkracht van de bak (HMI).

    TODO: nu nog gewoon aan/uit, de kracht wordt nog niet gebruikt. Inbouwen met de
          PWM uit picker/magneet (eerst hard pakken, dan zachter vasthouden).
    """
    ctx.devices.gripper.grab()


def magneet_uit(ctx) -> None:
    ctx.devices.gripper.release()
