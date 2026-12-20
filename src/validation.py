"""Validation of user-entered prediction inputs (pure functions, no GUI)."""
from __future__ import annotations

import math

from .config import (
    CATEGORICAL_FEATURES, FIELD_LABELS, FIELD_UNITS, NUMERIC_FEATURES, PHYSICAL_LIMITS,
)

NUTRIENTS = ("Nitrogen", "Phosphorus", "Potassium")


def _fmt(x: float) -> str:
    return f"{x:g}"


def validate_inputs(raw: dict, ranges: dict, categories: dict) -> tuple[dict, dict]:
    """Validate raw (string) form values.

    Parameters
    ----------
    raw: mapping of canonical field name -> text typed/selected by the user.
    ranges: mapping numeric field -> (min, max) supported by the dataset.
    categories: mapping categorical field -> list of supported categories.

    Returns ``(clean_values, errors)``.  ``errors`` maps field -> message and is
    empty when the input is valid.  This function never raises on bad input.
    """
    clean: dict = {}
    errors: dict = {}

    for field in NUMERIC_FEATURES:
        label = FIELD_LABELS[field]
        unit = FIELD_UNITS.get(field, "")
        text = str(raw.get(field, "") or "").strip().replace(",", ".")
        if not text:
            errors[field] = f"{label} is required."
            continue
        try:
            value = float(text)
        except ValueError:
            errors[field] = f"{label} must be a number."
            continue
        if math.isnan(value) or math.isinf(value):
            errors[field] = f"{label} must be a finite number."
            continue
        if field in NUTRIENTS and value < 0:
            errors[field] = f"{label} cannot be negative."
            continue
        if field in PHYSICAL_LIMITS:
            lo, hi = PHYSICAL_LIMITS[field]
            if not lo <= value <= hi:
                errors[field] = f"{label} must be between {_fmt(lo)} and {_fmt(hi)} {unit}".strip() + "."
                continue
        if field in ranges:
            lo, hi = ranges[field]
            if not lo <= value <= hi:
                span = f"{_fmt(lo)} to {_fmt(hi)}" + (f" {unit}" if unit else "")
                errors[field] = (
                    f"{label} is outside the range supported by the dataset ({span})."
                )
                continue
        clean[field] = value

    for field in CATEGORICAL_FEATURES:
        label = FIELD_LABELS[field]
        text = str(raw.get(field, "") or "").strip()
        if not text:
            errors[field] = f"Please select a {label.lower()}."
            continue
        match = next((c for c in categories.get(field, []) if c.lower() == text.lower()), None)
        if match is None:
            errors[field] = f"'{text}' is not a supported {label.lower()}."
            continue
        clean[field] = match

    return clean, errors
