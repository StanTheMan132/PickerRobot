"""Recipes: which part types go into one bag, and how many of each."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

MIN_COUNT = 1
MAX_COUNT = 25
FIELDS = {"part_type": str, "count": int, "bin": int, "vision_profile": str}
MIN_BAGS = 1


class RecipeError(Exception):
    pass


@dataclass(frozen=True)
class RecipeItem:
    part_type: str
    count: int
    bin: int
    vision_profile: str
    # From the HMI; recipe files may leave them out.
    gripper_type: int = 0
    magnet_percent: int = 100
    vibrate_s: float | None = None  # None = TRILDUUR from machinecyclus/instellingen.py


@dataclass(frozen=True)
class Recipe:
    name: str
    items: tuple[RecipeItem, ...]
    bags: int = 1  # N: how many bags the recipe asks for
    bag_length_mm: int | None = None


def load_recipe(path: str | Path) -> Recipe:
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise RecipeError(f"{path.name}: cannot read recipe: {e}") from e

    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        raise RecipeError(f"{path.name}: 'items' must be a non-empty list")

    out = []
    for i, raw in enumerate(items):
        where = f"{path.name}: items[{i}]"
        if not isinstance(raw, dict):
            raise RecipeError(f"{where} must be an object")
        for field, typ in FIELDS.items():
            if field not in raw:
                raise RecipeError(f"{where}: missing field '{field}'")
            value = raw[field]
            # bool is a subclass of int; don't accept True as a count
            if not isinstance(value, typ) or isinstance(value, bool):
                raise RecipeError(f"{where}: field '{field}' must be {typ.__name__}, got {value!r}")
        if not MIN_COUNT <= raw["count"] <= MAX_COUNT:
            raise RecipeError(f"{where}: field 'count' must be {MIN_COUNT}..{MAX_COUNT}, got {raw['count']}")
        out.append(RecipeItem(**{f: raw[f] for f in FIELDS}))

    bags = data.get("bags", 1)
    if not isinstance(bags, int) or isinstance(bags, bool) or bags < MIN_BAGS:
        raise RecipeError(f"{path.name}: field 'bags' must be an int >= {MIN_BAGS}, got {bags!r}")

    return Recipe(name=str(data.get("name", path.stem)), items=tuple(out), bags=bags)


def recipe_path(config, name: str | None = None) -> Path:
    """Path of a recipe file: config/recipes/<name>.json (default: the one in machine.toml)."""
    return config.config_dir / "recipes" / f"{name or config.run.recipe}.json"
