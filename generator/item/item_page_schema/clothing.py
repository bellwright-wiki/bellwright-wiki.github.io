from ..schema_common import (
    FieldExtractor,
    enum_value,
    field,
)
from .default import FIELDS as DEFAULT_FIELDS

FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Armor Slot": field(
        "ArmorSlot",
        transform=enum_value,
    ),
    "Hides Upper Clothing": field("bHideUpperClothing"),
    "Hides Lower Clothing": field("bHideLowerClothing"),
}
