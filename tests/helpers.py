"""Helpers for tests.

TEST FIXTURE ONLY: ``make_test_dataframe`` creates synthetic rows so the code
can be unit-tested without the real Kaggle dataset.  It is never imported by
the application and its output must never be treated as real agricultural data.
"""
import numpy as np
import pandas as pd

SOILS = ["Sandy", "Loamy", "Black", "Red", "Clayey"]
CROPS = ["Maize", "Wheat", "Paddy", "Cotton"]


def make_test_dataframe(n=240, seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "Temperature": rng.integers(25, 39, n),
        "Humidity": rng.integers(50, 73, n),
        "Moisture": rng.integers(25, 66, n),
        "Soil Type": rng.choice(SOILS, n),
        "Crop Type": rng.choice(CROPS, n),
        "Nitrogen": rng.integers(0, 45, n),
        "Potassium": rng.integers(0, 20, n),
        "Phosphorus": rng.integers(0, 45, n),
    })
    # Arbitrary learnable rule for testing only.
    df["Fertilizer Name"] = np.where(df["Nitrogen"] > 30, "Urea",
                             np.where(df["Phosphorus"] > 25, "DAP",
                             np.where(df["Potassium"] > 10, "14-35-14", "28-28")))
    return df


def write_kaggle_style_csv(path, df=None):
    """Write a CSV using the Kaggle file's spellings and column order."""
    df = make_test_dataframe() if df is None else df
    out = df.rename(columns={"Temperature": "Temparature", "Phosphorus": "Phosphorous"})
    out = out[["Temparature", "Humidity", "Moisture", "Soil Type", "Crop Type",
               "Nitrogen", "Potassium", "Phosphorous", "Fertilizer Name"]]
    out = out.rename(columns={"Humidity": "Humidity "})  # trailing space like the real file
    out.to_csv(path, index=False)
