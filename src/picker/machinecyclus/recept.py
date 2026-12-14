"""Het recept: welke onderdelen (i), hoeveel per zakje, en hoeveel zakjes (N)."""

from __future__ import annotations

import logging

from picker.hmi.koppeling import lees_recept
from picker.recipes import Recipe, RecipeError, RecipeItem, load_recipe, recipe_path

from . import instellingen as ins

log = logging.getLogger("picker.machinecyclus.recept")


def laad_recept(ctx) -> Recipe | None:
    """Lees het recept van de HMI, of zonder HMI uit config/recipes/.

    None (en een melding in het log) als dat niet lukt.
    """
    if ctx.hmi is not None:
        return lees_recept(ctx.hmi)
    try:
        return load_recipe(recipe_path(ctx.config))
    except RecipeError as e:
        log.warning("recept niet geladen: %s", e)
        return None


def recept_geldig(recept: Recipe | None) -> bool:
    """receptGeldig: er is een recept en elke bak heeft een positie in instellingen.py."""
    if recept is None:
        return False
    zonder_positie = sorted({item.bin for item in recept.items} - ins.BAK_POSITIES.keys())
    if zonder_positie:
        log.warning("recept %s: geen positie in BAK_POSITIES voor bak %s", recept.name, zonder_positie)
        return False
    return True


def huidig_onderdeel(ctx) -> RecipeItem:
    """onderdeel[i]"""
    return ctx.recipe.items[ctx.cyclus.i]


def positie_van(onderdeel: RecipeItem) -> tuple[float, float]:
    return ins.BAK_POSITIES[onderdeel.bin]


def triltijd(onderdeel: RecipeItem) -> float:
    return onderdeel.vibrate_s if onderdeel.vibrate_s else ins.TRILDUUR


def laatste_onderdeel(ctx) -> bool:
    return ctx.cyclus.i >= len(ctx.recipe.items) - 1


def aantal_zakjes(ctx) -> int:
    """N"""
    return ctx.recipe.bags
