"""Dataset loading, validation and cleaning."""
from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path

import pandas as pd

from .config import (
    CATEGORICAL_FEATURES, COLUMN_ALIASES, DATASET_PATH, MIN_DATASET_ROWS,
    NUMERIC_FEATURES, PHYSICAL_LIMITS, REQUIRED_COLUMNS, TARGET,
)

logger = logging.getLogger(__name__)

MISSING_DATASET_HELP = (
    "The fertilizer dataset was not found at:\n  {path}\n\n"
    "To fix this:\n"
    "1. Open https://www.kaggle.com/datasets/gdabhishek/fertilizer-prediction\n"
    "   (a free Kaggle account is required to download).\n"
    "2. Download and unzip the file (it is usually called 'Fertilizer Prediction.csv').\n"
    "3. Rename it to 'fertilizer_dataset.csv' and place it in the 'dataset' folder.\n"
    "4. Restart the application (or press 'Retrain model' on the Settings page)."
)


class DatasetError(Exception):
    """Raised when the dataset is missing or unusable."""


def normalise_key(name: object) -> str:
    """Lower-case a column name and strip everything but letters/digits."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


_ALIAS_LOOKUP = {
    normalise_key(alias): canonical
    for canonical, aliases in COLUMN_ALIASES.items()
    for alias in aliases
}


def dataset_hash(path: Path | str | None = None) -> str:
    """SHA-256 of the dataset file; used to detect when retraining is needed."""
    digest = hashlib.sha256()
    with open(Path(path or DATASET_PATH), "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _map_columns(raw: pd.DataFrame) -> pd.DataFrame:
    mapping: dict[str, str] = {}
    for col in raw.columns:
        canonical = _ALIAS_LOOKUP.get(normalise_key(col))
        if canonical:
            if canonical in mapping.values():
                raise DatasetError(f"More than one column maps to '{canonical}'.")
            mapping[col] = canonical
    missing = [c for c in REQUIRED_COLUMNS if c not in mapping.values()]
    if missing:
        raise DatasetError(
            "The dataset is missing required column(s): " + ", ".join(missing)
            + ".\nColumns found: " + ", ".join(map(str, raw.columns))
        )
    return raw.rename(columns=mapping)[REQUIRED_COLUMNS].copy()


def _consolidate_categories(series: pd.Series) -> pd.Series:
    """Merge spellings that differ only by case/whitespace (e.g. 'sandy', 'Sandy ')."""
    lowered = series.str.lower()
    best = {key: grp.value_counts().idxmax() for key, grp in series.groupby(lowered)}
    return lowered.map(best)


def load_dataset(path: Path | str | None = None) -> tuple[pd.DataFrame, dict]:
    """Load, validate and clean the dataset.

    Returns ``(dataframe, report)`` where ``report`` describes what was cleaned.
    Raises :class:`DatasetError` with a user-readable message on any problem.
    Never fabricates data.
    """
    path = Path(path or DATASET_PATH)
    if not path.exists():
        raise DatasetError(MISSING_DATASET_HELP.format(path=path))
    try:
        raw = pd.read_csv(path)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, OSError) as exc:
        raise DatasetError(f"Could not read '{path.name}' as a CSV file: {exc}") from exc

    df = _map_columns(raw)
    report = {"path": str(path), "rows_raw": int(len(raw)), "columns_mapped": list(df.columns)}

    for col in CATEGORICAL_FEATURES + [TARGET]:
        df[col] = (df[col].astype("string").str.strip()
                   .str.replace(r"\s+", " ", regex=True))
    for col in NUMERIC_FEATURES:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    before = len(df)
    df = df.replace({"": pd.NA}).dropna()
    report["rows_removed_missing_or_non_numeric"] = int(before - len(df))

    before = len(df)
    valid = pd.Series(True, index=df.index)
    for col in ("Temperature",):
        valid &= df[col].notna()
    for col in ("Humidity", "Moisture", "Nitrogen", "Phosphorus", "Potassium"):
        valid &= df[col] >= 0
    for col, (lo, hi) in PHYSICAL_LIMITS.items():
        valid &= df[col].between(lo, hi)
    df = df[valid]
    report["rows_removed_invalid_values"] = int(before - len(df))

    for col in CATEGORICAL_FEATURES + [TARGET]:
        df[col] = _consolidate_categories(df[col]).astype(object)

    before = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    report["duplicates_removed"] = int(before - len(df))
    report["rows_clean"] = int(len(df))

    if len(df) < MIN_DATASET_ROWS:
        raise DatasetError(
            f"Only {len(df)} usable rows remain after cleaning "
            f"(at least {MIN_DATASET_ROWS} are required)."
        )
    if df[TARGET].nunique() < 2:
        raise DatasetError("The target column has fewer than two fertilizer classes.")

    report["classes"] = sorted(df[TARGET].unique())
    logger.info("Dataset loaded: %s", report)
    return df, report


if __name__ == "__main__":  # python -m src.data_loader  -> quick dataset check
    try:
        frame, rep = load_dataset()
        print(frame.head())
        print(rep)
    except DatasetError as err:
        print(err)
