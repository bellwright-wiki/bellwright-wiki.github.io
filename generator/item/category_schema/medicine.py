from ..schema_common import (
    FieldExtractor,
    context_field,
    field,
    healing_status_effect_field,
    tier,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier,
    "Healing Value": healing_status_effect_field("HealingValue"),
    "Healing Duration": healing_status_effect_field("Duration"),
    "Healing Interval": healing_status_effect_field("Interval"),
    "Healing Cancelled by Damage": healing_status_effect_field("bIsCancelledByDamage"),
    "Damage Cancellation Threshold": healing_status_effect_field(
        "CancelDamageThreshold"
    ),
}
