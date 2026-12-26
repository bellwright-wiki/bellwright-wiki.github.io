import pytest

from generator.indexer.merchant_scanner import (
    _animal_offers,
    _display_name,
    _quantity,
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
