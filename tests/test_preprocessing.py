import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.data_loader import DatasetError, load_dataset
from src.preprocessing import build_preprocessor, split_data
from src.config import NUMERIC_FEATURES
from tests.helpers import make_test_dataframe, write_kaggle_style_csv


class TestLoader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "d.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file_gives_instructions(self):
        with self.assertRaises(DatasetError) as ctx:
            load_dataset(self.path)
        self.assertIn("kaggle", str(ctx.exception).lower())

    def test_kaggle_column_names_are_mapped(self):
        write_kaggle_style_csv(self.path)
        df, report = load_dataset(self.path)
        self.assertIn("Temperature", df.columns)
        self.assertIn("Phosphorus", df.columns)
        self.assertEqual(report["rows_raw"], 240)

    def test_missing_column(self):
        make_test_dataframe().drop(columns=["Potassium"]).to_csv(self.path, index=False)
        with self.assertRaises(DatasetError):
            load_dataset(self.path)

    def test_cleaning_duplicates_missing_invalid_case(self):
        df = make_test_dataframe(60)
        df = pd.concat([df, df.iloc[:5]])                      # 5 duplicates
        df.loc[df.index[0], "Nitrogen"] = np.nan                # missing
        df.iloc[3, df.columns.get_loc("Humidity")] = 500        # invalid
        df.iloc[7, df.columns.get_loc("Soil Type")] = " sandy " # inconsistent category
        df.to_csv(self.path, index=False)
        clean, report = load_dataset(self.path)
        self.assertGreater(report["duplicates_removed"], 0)
        self.assertGreaterEqual(report["rows_removed_missing_or_non_numeric"], 1)
        self.assertGreaterEqual(report["rows_removed_invalid_values"], 1)
        self.assertNotIn("sandy", set(clean["Soil Type"]))

    def test_garbage_file(self):
        self.path.write_text("", encoding="utf-8")
        with self.assertRaises(DatasetError):
            load_dataset(self.path)


class TestSplitAndPreprocessor(unittest.TestCase):
    def test_stratified_split_keeps_all_classes(self):
        s = split_data(make_test_dataframe())
        self.assertTrue(s["stratified"])
        self.assertEqual(set(s["y_train"]), set(s["y_test"]))

    def test_scaler_fitted_on_training_only(self):
        s = split_data(make_test_dataframe())
        prep = build_preprocessor().fit(s["X_train"])
        scaler = prep.named_transformers_["num"]
        np.testing.assert_allclose(scaler.mean_, s["X_train"][NUMERIC_FEATURES].mean().values)

    def test_unseen_category_does_not_crash(self):
        s = split_data(make_test_dataframe())
        prep = build_preprocessor().fit(s["X_train"])
        row = s["X_test"].iloc[[0]].copy()
        row["Soil Type"] = "Peaty"
        prep.transform(row)


if __name__ == "__main__":
    unittest.main()
