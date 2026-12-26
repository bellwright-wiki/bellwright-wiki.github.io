import pytest

from generator.indexer.item_scanner import _object_class_name, template_name

pytestmark = pytest.mark.unit


def test_item_scanner_normalizes_template_and_blueprint_class_names():
    assert (
        template_name(
            {
                "Template": {
                    "ObjectName": "BlueprintGeneratedClass'/Game/Items/Sword.Sword_C'"
                }
            }
        )
        == "Sword"
    )
    assert (
        _object_class_name(
            {"ObjectName": "BlueprintGeneratedClass'/Game/Items/Sword.Sword_C'"}
        )
        == "Sword"
    )


def test_item_scanner_rejects_malformed_class_references():
    assert _object_class_name(None) == ""
    assert template_name({}) == ""


def test_item_scanner_recognizes_concrete_blueprints_inheriting_item_template(tmp_path):
    from generator.indexer.item_scanner import is_item_asset

    source = tmp_path / "Sword.json"

    class Assets:
        def objects(self, path):
            return [
                {
                    "Name": "Sword_C",
                    "Type": "BlueprintGeneratedClass",
                    "ClassFlags": "",
                    "SuperStruct": {"ObjectName": "Class'/Script/MistItemTemplate'"},
                }
            ]

    assert is_item_asset(source, Assets())


def test_item_scanner_rejects_abstract_blueprints(tmp_path):
    from generator.indexer.item_scanner import is_item_asset

    class Assets:
        def objects(self, path):
            return [
                {
                    "Name": "Base_C",
                    "Type": "BlueprintGeneratedClass",
                    "ClassFlags": "CLASS_Abstract",
                    "SuperStruct": {"ObjectName": "Class'/Script/MistItemTemplate'"},
                }
            ]

    assert not is_item_asset(tmp_path / "Base.json", Assets())
