"""Preprocessing: encoding, scaling and train/test splitting."""
from __future__ import annotations

import logging
import math

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import (
    CATEGORICAL_FEATURES, FEATURES, NUMERIC_FEATURES, RANDOM_STATE, TARGET, TEST_SIZE,
)

logger = logging.getLogger(__name__)


def build_preprocessor() -> ColumnTransformer:
    """Scale numeric columns, one-hot encode categorical ones.

    The transformer is meant to live *inside* a Pipeline so it is fitted on
    training data only (no leakage), including during cross-validation.
    """
    return ColumnTransformer(
        [
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )


def dataset_summary(df: pd.DataFrame) -> dict:
    """Shape, dtypes, missing values and duplicates of a dataframe."""
    return {
        "shape": tuple(df.shape),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "missing_values": {c: int(n) for c, n in df.isna().sum().items()},
        "duplicate_rows": int(df.duplicated().sum()),
        "class_counts": {k: int(v) for k, v in df[TARGET].value_counts().items()},
    }


def split_data(df: pd.DataFrame) -> dict:
    """Split into train/test sets, stratified when the class counts allow it."""
    X, y = df[FEATURES], df[TARGET]
    counts = y.value_counts()
    n_test = math.ceil(len(df) * TEST_SIZE)
    stratify = y if (counts.min() >= 2 and n_test >= len(counts)) else None
    if stratify is None:
        logger.warning("Stratified split not possible (rare classes); using a plain random split.")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=stratify
    )
    return {
        "X_train": X_train, "X_test": X_test, "y_train": y_train, "y_test": y_test,
        "stratified": stratify is not None,
    }
