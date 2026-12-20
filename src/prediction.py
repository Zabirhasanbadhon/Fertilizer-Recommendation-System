"""Thin wrapper around the trained pipeline."""
from __future__ import annotations

import pandas as pd

from .config import FEATURES


class Predictor:
    """Predict a fertilizer class (and probabilities, when supported)."""

    def __init__(self, bundle: dict, metrics: dict):
        self.pipeline = bundle["pipeline"]
        self.model_name = bundle["model_name"]
        self.classes = list(bundle["classes"])
        self.metrics = metrics

    @property
    def supports_probability(self) -> bool:
        return hasattr(self.pipeline, "predict_proba")

    def predict(self, clean: dict) -> dict:
        """Return label, confidence (or None) and the top-3 classes.

        ``clean`` must contain all FEATURES (already validated).
        """
        row = pd.DataFrame([{f: clean[f] for f in FEATURES}], columns=FEATURES)
        label = str(self.pipeline.predict(row)[0])
        confidence, top3 = None, []
        if self.supports_probability:
            probs = self.pipeline.predict_proba(row)[0]
            names = [str(c) for c in self.pipeline.classes_]
            ranked = sorted(zip(names, probs), key=lambda t: t[1], reverse=True)
            top3 = [(n, float(p)) for n, p in ranked[:3]]
            confidence = float(dict(zip(names, probs))[label])
        return {"label": label, "confidence": confidence, "top3": top3}
