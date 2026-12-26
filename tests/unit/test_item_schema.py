import pytest

pytestmark = pytest.mark.unit


def test_item_page_schema_exposes_named_extractors():
    from generator.renderer.item_page_schema import FIELDS

    assert "Name" in FIELDS
    assert "Description" in FIELDS
    assert callable(FIELDS["Name"])


def test_category_schema_mapping_selects_specialized_and_default_modules():
    from types import SimpleNamespace

    from generator.renderer.item_category_schema.mapping import schema_module

    index = SimpleNamespace(nodes={})
    weapons = SimpleNamespace(
        class_name="MistWeaponCategory", title="Weapons", group_ancestors=()
    )
    fallback = SimpleNamespace(
        class_name="UnknownCategory", title="Miscellaneous", group_ancestors=()
    )
    assert schema_module(index, weapons).__name__.endswith("weapons")
    assert schema_module(index, fallback).__name__.endswith("default")


def test_each_category_schema_exports_field_extractors():
    from importlib import import_module
    from pkgutil import iter_modules

    import generator.renderer.item_category_schema as package

    excluded = {"common", "default", "mapping"}
    names = sorted(
        module.name
        for module in iter_modules(package.__path__)
        if module.name not in excluded
    )
    assert names
    for name in names:
        module = import_module(f"generator.renderer.item_category_schema.{name}")
        assert isinstance(module.FIELDS, dict)
        assert module.FIELDS
        assert all(callable(extractor) for extractor in module.FIELDS.values())
