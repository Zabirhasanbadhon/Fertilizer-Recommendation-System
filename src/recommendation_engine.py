"""Combines the model prediction with dataset context and reference info."""
from __future__ import annotations

from datetime import datetime

import pandas as pd

from .config import FIELD_LABELS, NUMERIC_FEATURES, TARGET
from .fertilizer_info import get_fertilizer_info
from .prediction import Predictor

NPK = ["Nitrogen", "Phosphorus", "Potassium"]


def npk_reference(df: pd.DataFrame, fertilizer: str, crop: str | None = None) -> dict:
    """Observed NPK values in the dataset for records labelled ``fertilizer``.

    These are statistics of the training data, NOT agronomic requirements.
    """
    subset = df[df[TARGET] == fertilizer]
    scope = "fertilizer"
    if crop is not None:
        by_crop = subset[subset["Crop Type"] == crop]
        if len(by_crop) >= 3:
            subset, scope = by_crop, "fertilizer + crop"
    stats = {}
    for col in NPK:
        if len(subset):
            stats[col] = {"min": float(subset[col].min()), "median": float(subset[col].median()),
                          "max": float(subset[col].max())}
    return {"n_records": int(len(subset)), "scope": scope, "stats": stats}


class Recommender:
    def __init__(self, predictor: Predictor, df: pd.DataFrame):
        self.predictor = predictor
        self.df = df

    def recommend(self, clean: dict) -> dict:
        pred = self.predictor.predict(clean)
        fert = pred["label"]
        model = self.predictor.model_name
        ref = npk_reference(self.df, fert, clean["Crop Type"])

        parts = [f"The {model} model predicts '{fert}' for the entered conditions"]
        if pred["confidence"] is not None:
            parts[0] += (f", with an estimated class probability of {pred['confidence']:.1%} "
                         "(model confidence, not a guarantee of effectiveness).")
        else:
            parts[0] += ". This model does not provide probability estimates."
        importance = self.predictor.metrics.get("feature_importance") or {}
        if importance:
            top = sorted(importance.items(), key=lambda kv: kv[1]["mean"], reverse=True)[:3]
            names = ", ".join(FIELD_LABELS.get(k, k) for k, v in top if v["mean"] > 0)
            if names:
                parts.append(
                    "Across the held-out test set, the inputs that most affected the model's "
                    f"accuracy were: {names} (global permutation importance, not an explanation "
                    "of this single prediction).")
        if ref["n_records"]:
            parts.append(f"The dataset contains {ref['n_records']} record(s) labelled '{fert}' "
                         f"({ref['scope']} subset); their NPK ranges are shown for comparison.")

        timestamp = datetime.now().isoformat(timespec="seconds")
        record = {
            "timestamp": timestamp,
            "temperature": clean["Temperature"], "humidity": clean["Humidity"],
            "moisture": clean["Moisture"], "soil_type": clean["Soil Type"],
            "crop_type": clean["Crop Type"], "nitrogen": clean["Nitrogen"],
            "phosphorus": clean["Phosphorus"], "potassium": clean["Potassium"],
            "fertilizer": fert, "model_name": model, "confidence": pred["confidence"],
        }
        return {
            "fertilizer": fert, "confidence": pred["confidence"], "top3": pred["top3"],
            "model_name": model, "inputs": dict(clean), "timestamp": timestamp,
            "explanation": " ".join(parts), "fertilizer_info": get_fertilizer_info(fert),
            "dataset_reference": ref, "record": record,
        }
