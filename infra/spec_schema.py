"""
Per-category product specification schema.

Different product categories have fundamentally different spec fields — a
camera's sensor/GPS/ADAS fields don't apply to earbuds. One canonical mapping
here keeps the UI and the skill docs (skills/spec_extraction/SKILL.md,
skills/competitive_analysis/SKILL.md) in agreement about what to expect.
"""

DEFAULT_SPEC_FIELDS = ["sensor", "wifi", "gps", "adas", "storage"]

SPEC_FIELDS_BY_CATEGORY: dict[str, list[str]] = {
    "IP Camera": DEFAULT_SPEC_FIELDS,
    "Dashcam": DEFAULT_SPEC_FIELDS,
    "TWS": ["battery_life", "driver_size", "bluetooth_version", "anc", "water_resistance"],
    "Smartwatch": ["battery_life", "display", "gps", "water_resistance", "sensors"],
}


def spec_fields_for(category: str) -> list[str]:
    """Return the spec field names expected for a product category."""
    return SPEC_FIELDS_BY_CATEGORY.get(category, DEFAULT_SPEC_FIELDS)
