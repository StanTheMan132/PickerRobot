"""Recipes: which part types go into one bag, and how many of each."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

MIN_COUNT = 1
MAX_COUNT = 25
FIELDS = {"part_type": str, "count": int, "bin": int, "vision_profile": str}


class RecipeError(Exception):
    pass


@dataclass(frozen=True)
class RecipeItem:
    part_type: str
    count: int
    bin: int
    vision_profile: str


@dataclass(frozen=True)
class Recipe:
    name: str
    items: tuple[RecipeItem, ...]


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

    return Recipe(name=str(data.get("name", path.stem)), items=tuple(out))
