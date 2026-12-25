from ..schema_common import (
    FieldExtractor,
    enum_value,
    field,
)
from .default import FIELDS as DEFAULT_FIELDS

FIELDS: dict[str, FieldExtractor] = {
    **DEFAULT_FIELDS,
    "Equipment Slot": field(
        "ArmorSlot",
        transform=enum_value,
    ),
    "Capacity": field("Capacity"),
    "Human-Drivable": field("bIsDriveableByHuman"),
}
