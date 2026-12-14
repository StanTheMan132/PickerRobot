import json

import pytest

from picker.recipes import RecipeError, load_recipe


def write(tmp_path, data):
    p = tmp_path / "r.json"
    p.write_text(json.dumps(data))
    return p


def item(**kw):
    d = {"part_type": "M8_nut", "count": 4, "bin": 1, "vision_profile": "M8_nut"}
    d.update(kw)
    return d


def test_example_recipe_loads():
    r = load_recipe("config/recipes/example.json")
    assert r.name == "example"
    assert len(r.items) == 3
    assert r.items[0].count == 4
    assert r.bags == 2


@pytest.mark.parametrize("count", [0, 26, 2.5, "4", True])
def test_bad_count_raises(tmp_path, count):
    p = write(tmp_path, {"name": "x", "items": [item(count=count)]})
    with pytest.raises(RecipeError) as e:
        load_recipe(p)
    assert "r.json" in str(e.value) and "count" in str(e.value)


@pytest.mark.parametrize("count", [1, 25])
def test_count_bounds_accepted(tmp_path, count):
    assert load_recipe(write(tmp_path, {"name": "x", "items": [item(count=count)]})).items[0].count == count


def test_missing_field_raises(tmp_path):
    it = item()
    del it["bin"]
    with pytest.raises(RecipeError, match="bin"):
        load_recipe(write(tmp_path, {"name": "x", "items": [it]}))


def test_no_items_raises(tmp_path):
    with pytest.raises(RecipeError, match="items"):
        load_recipe(write(tmp_path, {"name": "x", "items": []}))


def test_invalid_json_raises(tmp_path):
    p = tmp_path / "r.json"
    p.write_text("{nope")
    with pytest.raises(RecipeError, match="r.json"):
        load_recipe(p)


def test_bags_defaults_to_one(tmp_path):
    assert load_recipe(write(tmp_path, {"name": "x", "items": [item()]})).bags == 1


@pytest.mark.parametrize("bags", [0, -1, 1.5, "2", True])
def test_bad_bags_raises(tmp_path, bags):
    with pytest.raises(RecipeError, match="bags"):
        load_recipe(write(tmp_path, {"name": "x", "bags": bags, "items": [item()]}))
