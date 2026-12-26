from pathlib import Path

import pytest

from generator.indexer.merchant_scanner import (
    _animal_offers,
    _display_name,
    _quantity,
    _table_offers,
)


@pytest.mark.unit
def test_merchant_display_name_normalizes_unreal_template_suffixes():
    assert _display_name("Blacksmith_NpcTemplate_C") == "Blacksmith"
    assert _display_name("TownMerchantNPCTemplate") == "Town Merchant"
    assert _display_name("AICaravan_Merchant") == "AICaravan Merchant"


@pytest.mark.unit
def test_merchant_quantity_formats_fixed_and_variable_ranges():
    assert _quantity(None, None) == ""
    assert _quantity(4, None) == "4"
    assert _quantity(None, 7) == "7"
    assert _quantity(3, 3) == "3"
    assert _quantity(2, 5) == "2–5"


@pytest.mark.unit
def test_animal_merchant_offers_are_normalized_and_sorted():
    class FakeCache:
        @staticmethod
        def referenced_asset(_reference):
            return None

    profile = {
        "AnimalOrdersArray": [
            {
                "AnimalDataTemplate": "/Game/Animals/Zebra.Zebra",
                "Breed": "/Game/Breeds/Black.Black",
                "bSellOrder": True,
                "MinQuantity": 1,
                "MaxQuantity": 2,
                "Price": 100,
            },
            {
                "AnimalDataTemplate": "/Game/Animals/Sheep.Sheep",
                "bSellOrder": False,
                "MinQuantity": 3,
                "MaxQuantity": 3,
                "Price": 50,
            },
        ]
    }

    offers = _animal_offers(FakeCache(), profile)

    assert [offer["item"] for offer in offers] == ["Sheep", "Zebra"]
    assert offers[0]["action"] == "Buys"
    assert offers[0]["quantity"] == "3"
    assert offers[1]["action"] == "Sells"
    assert offers[1]["quantity"] == "1–2"
    assert offers[1]["breed"] == "Black"


@pytest.mark.unit
def test_table_offers_resolve_item_names_and_sort_buy_orders_first():
    item_path = Path("assets/IronIngot.json")

    class FakeCache:
        @staticmethod
        def table_rows(_path):
            return {
                "sell": {
                    "ItemClass": {"ObjectPath": "/Game/Items/Wood.Wood"},
                    "bSellOrder": True,
                    "MinQuantity": 2,
                    "MaxQuantity": 5,
                    "Price": 20,
                },
                "buy": {
                    "ItemClass": {"ObjectPath": "/Game/Items/Iron.Iron"},
                    "bSellOrder": False,
                    "MinQuantity": 1,
                    "MaxQuantity": 1,
                    "Price": 10,
                },
                "invalid": {"bSellOrder": True},
            }

        @staticmethod
        def referenced_asset(reference):
            if not isinstance(reference, dict):
                return None
            path = reference.get("ObjectPath", "")
            if path.endswith("Iron.Iron"):
                return item_path
            return None

        @staticmethod
        def properties(_path):
            return {"Name": "Iron Ingot", "Icon": {"ObjectPath": "/Game/UI/Iron"}}

    offers = _table_offers(FakeCache(), Path("orders.json"), {})

    assert [offer["item"] for offer in offers] == ["Iron Ingot", "Wood"]
    assert offers[0]["action"] == "Buys"
    assert offers[0]["asset_path"] == item_path
    assert offers[0]["quantity"] == "1"
    assert offers[1]["action"] == "Sells"
    assert offers[1]["quantity"] == "2–5"
    assert offers[1]["price"] == 20
