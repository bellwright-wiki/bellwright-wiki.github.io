import pytest

from generator.cache.animal import (
    AnimalCache,
    display_reference,
    reference_name,
    text_value,
)

pytestmark = pytest.mark.unit


def test_animal_cache_discovers_nested_assets_in_stable_order(tmp_path):
    root = tmp_path / "Bellwright/Content/Mist/Data/Characters/Animals/Templates"
    (root / "Horse/Breeds").mkdir(parents=True)
    (root / "Horse/Breeds/ZebraBreed.json").write_text("{}")
    (root / "Horse/Breeds/ArabianBreed.json").write_text("{}")
    cache = AnimalCache(tmp_path)
    assert [p.stem for p in cache.horse_breeds()] == ["ArabianBreed", "ZebraBreed"]


def test_animal_cache_handles_missing_roots_and_reference_shapes(tmp_path):
    cache = AnimalCache(tmp_path)
    assert cache.animal_templates() == ()
    assert cache.husbandry_facilities() == ()
    value = {"ObjectPath": "'/Game/Animals/WolfTemplate.WolfTemplate_C'"}
    assert reference_name(value) == "WolfTemplate"
    assert display_reference(value) == "Wolf"
    assert text_value({"LocalizedString": "  Wolf  "}) == "Wolf"


def test_animal_cache_memoizes_loaded_objects(monkeypatch, tmp_path):
    from generator.cache import animal as animal_cache

    calls = []
    monkeypatch.setattr(
        animal_cache,
        "load_json",
        lambda path: calls.append(path) or [{"Properties": {"Name": "Cow"}}],
    )
    cache = AnimalCache(tmp_path)
    source = tmp_path / "Cow.json"
    assert cache.properties(source)["Name"] == "Cow"
    assert cache.properties(source)["Name"] == "Cow"
    assert calls == [source]
