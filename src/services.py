"""Application context: wires data, model, database and recommender together.

Keeping this separate from the GUI means the whole workflow can be tested
without Tkinter.
"""
from __future__ import annotations

import logging

from .config import DATASET_PATH, DB_PATH, METRICS_PATH, MODEL_PATH, NUMERIC_FEATURES, CATEGORICAL_FEATURES
from .data_loader import DatasetError, load_dataset
from .database import HistoryDB, HistoryError
from .prediction import Predictor
from .recommendation_engine import Recommender
from .train_model import load_or_train
from .validation import validate_inputs

logger = logging.getLogger(__name__)


class AppContext:
    def __init__(self, dataset_path=DATASET_PATH, model_path=MODEL_PATH,
                 metrics_path=METRICS_PATH, db_path=DB_PATH):
        self.dataset_path, self.model_path = dataset_path, model_path
        self.metrics_path, self.db_path = metrics_path, db_path
        self.df = None
        self.dataset_report: dict = {}
        self.bundle = self.metrics = self.predictor = self.recommender = None
        self.db: HistoryDB | None = None
        self.errors: list[str] = []
        self.loading = True
        self.trained_now = False
        self.last_result: dict | None = None

    # ---- loading -------------------------------------------------------
    def initialize(self, progress=None) -> None:
        self.errors = []
        try:
            self.db = HistoryDB(self.db_path)
        except HistoryError as exc:
            self.errors.append(str(exc))
        self._load_dataset()
        if self.df is not None:
            self._load_model(progress=progress)
        self.loading = False

    def _load_dataset(self) -> None:
        try:
            self.df, self.dataset_report = load_dataset(self.dataset_path)
        except DatasetError as exc:
            logger.error("Dataset problem: %s", exc)
            self.df, self.dataset_report = None, {}
            self.predictor = self.recommender = self.metrics = None
            self.errors.append(str(exc))

    def _load_model(self, force=False, progress=None) -> None:
        try:
            self.bundle, self.metrics, self.trained_now = load_or_train(
                self.df, self.dataset_path, force=force, progress=progress,
                model_path=self.model_path, metrics_path=self.metrics_path)
            self.predictor = Predictor(self.bundle, self.metrics)
            self.recommender = Recommender(self.predictor, self.df)
        except Exception as exc:  # keep the app alive and tell the user why
            logger.exception("Model could not be prepared")
            self.predictor = self.recommender = self.metrics = None
            self.errors.append(f"Model could not be trained or loaded: {exc}")

    def retrain(self, progress=None) -> None:
        """Reload the dataset from disk and retrain from scratch."""
        self.errors = [e for e in self.errors if "Database" in e]
        self._load_dataset()
        if self.df is not None:
            self._load_model(force=True, progress=progress)

    # ---- state helpers -------------------------------------------------
    @property
    def model_ready(self) -> bool:
        return self.predictor is not None

    @property
    def status_message(self) -> str:
        if self.loading:
            return "Loading dataset and model..."
        if self.model_ready:
            return ""
        return "\n\n".join(self.errors) or "The model is not available."

    @property
    def categories(self) -> dict:
        if self.metrics:
            return self.metrics["categories"]
        if self.df is not None:
            return {c: sorted(self.df[c].unique()) for c in CATEGORICAL_FEATURES}
        return {c: [] for c in CATEGORICAL_FEATURES}

    @property
    def ranges(self) -> dict:
        if self.metrics:
            return {k: tuple(v) for k, v in self.metrics["numeric_ranges"].items()}
        if self.df is not None:
            return {c: (float(self.df[c].min()), float(self.df[c].max())) for c in NUMERIC_FEATURES}
        return {}

    # ---- workflow ------------------------------------------------------
    def recommend(self, raw: dict) -> tuple[dict | None, dict]:
        """Validate, predict and save to history. Returns (result, errors)."""
        if not self.model_ready:
            return None, {"_": self.status_message or "The model is not available."}
        clean, errors = validate_inputs(raw, self.ranges, self.categories)
        if errors:
            return None, errors
        try:
            result = self.recommender.recommend(clean)
        except Exception as exc:
            logger.exception("Prediction failed")
            return None, {"_": f"Prediction failed: {exc}"}
        result["history_saved"], result["history_error"] = False, None
        try:
            if self.db is None:
                raise HistoryError("History database is unavailable.")
            result["record"]["id"] = self.db.add(result["record"])
            result["history_saved"] = True
        except HistoryError as exc:
            result["history_error"] = str(exc)
        self.last_result = result
        logger.info("Prediction: %s (%s)", result["fertilizer"], result["model_name"])
        return result, {}
