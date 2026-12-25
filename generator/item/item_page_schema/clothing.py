from ..schema_common import FieldExtractor, field
from .default import FIELDS as DEFAULT_FIELDS

FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Armor Slot": field("ArmorSlot"),
    "Armor": field("Armor"),
    "Hides Upper Clothing": field("bHideUpperDefaultClothing"),
    "Hides Lower Clothing": field("bHideLowerDefaultClothing"),
}
