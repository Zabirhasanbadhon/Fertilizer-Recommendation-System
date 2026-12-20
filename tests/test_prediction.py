import tempfile
import unittest
from pathlib import Path

from src.config import FEATURES
from src.prediction import Predictor
from src.recommendation_engine import Recommender
from src.report_generator import generate_prediction_pdf
from src.services import AppContext
from src.train_model import load_artifacts, load_or_train, train_and_evaluate
from tests.helpers import make_test_dataframe, write_kaggle_style_csv

REQUIRED = {"Random Forest", "Decision Tree", "KNN", "SVM", "Logistic Regression",
            "Gradient Boosting", "Extra Trees"}


class TestTrainingAndPrediction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = make_test_dataframe()
        cls.bundle, cls.metrics = train_and_evaluate(cls.df)

    def test_all_models_trained_with_metrics(self):
        self.assertEqual(set(self.metrics["models"]), REQUIRED)
        for name, m in self.metrics["models"].items():
            self.assertNotIn("error", m, name)
            for key in ("accuracy", "precision_macro", "recall_weighted", "f1_macro",
                        "classification_report", "confusion_matrix"):
                self.assertIn(key, m)

    def test_selection_not_by_accuracy_and_recorded(self):
        self.assertEqual(self.metrics["selection_criterion"], "cv_f1_macro_mean")
        self.assertIn(self.metrics["best_model"], REQUIRED)

    def test_predict_returns_known_label_and_probabilities(self):
        p = Predictor(self.bundle, self.metrics)
        row = self.df.iloc[0][FEATURES].to_dict()
        out = p.predict(row)
        self.assertIn(out["label"], self.metrics["classes"])
        self.assertTrue(0 <= out["confidence"] <= 1)
        self.assertLessEqual(len(out["top3"]), 3)
        self.assertLessEqual(sum(pr for _, pr in out["top3"]), 1.0001)

    def test_recommender_and_pdf(self):
        rec = Recommender(Predictor(self.bundle, self.metrics), self.df)
        result = rec.recommend(self.df.iloc[0][FEATURES].to_dict())
        self.assertIn("predicts", result["explanation"])
        self.assertEqual(result["record"]["fertilizer"], result["fertilizer"])
        with tempfile.TemporaryDirectory() as tmp:
            pdf = generate_prediction_pdf(Path(tmp) / "r.pdf", result["record"])
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))

    def test_save_load_and_retrain_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            csv = tmp / "d.csv"
            write_kaggle_style_csv(csv, self.df)
            mp, jp = tmp / "m.pkl", tmp / "m.json"
            from src.data_loader import load_dataset
            df, _ = load_dataset(csv)
            _, _, trained = load_or_train(df, csv, model_path=mp, metrics_path=jp)
            self.assertTrue(trained)
            _, _, trained = load_or_train(df, csv, model_path=mp, metrics_path=jp)
            self.assertFalse(trained)                      # reused saved model
            load_artifacts(mp, jp)
            write_kaggle_style_csv(csv, make_test_dataframe(250, seed=5))
            df2, _ = load_dataset(csv)
            _, _, trained = load_or_train(df2, csv, model_path=mp, metrics_path=jp)
            self.assertTrue(trained)                       # dataset changed -> retrain


class TestServices(unittest.TestCase):
    def test_missing_dataset_does_not_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            ctx = AppContext(Path(tmp) / "none.csv", Path(tmp) / "m.pkl",
                             Path(tmp) / "m.json", Path(tmp) / "h.db")
            ctx.initialize()
            self.assertFalse(ctx.model_ready)
            self.assertIn("dataset", ctx.status_message.lower())
            result, errors = ctx.recommend({})
            self.assertIsNone(result)
            self.assertTrue(errors)

    def test_full_workflow_saves_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            write_kaggle_style_csv(tmp / "d.csv")
            ctx = AppContext(tmp / "d.csv", tmp / "m.pkl", tmp / "m.json", tmp / "h.db")
            ctx.initialize()
            self.assertTrue(ctx.model_ready, ctx.status_message)
            raw = {k: str(v) for k, v in make_test_dataframe().iloc[1][FEATURES].items()}
            result, errors = ctx.recommend(raw)
            self.assertEqual(errors, {})
            self.assertTrue(result["history_saved"])
            self.assertEqual(ctx.db.count(), 1)
            bad, errors = ctx.recommend({**raw, "Nitrogen": "-5"})
            self.assertIsNone(bad)
            self.assertEqual(ctx.db.count(), 1)


if __name__ == "__main__":
    unittest.main()
