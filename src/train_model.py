"""Model training, comparison, selection and persistence.

Selection methodology (avoids test-set leakage and does not rely on accuracy):
  * Every model is evaluated by stratified cross-validation on the TRAINING
    split only, scored with macro F1 (all classes weigh equally).
  * The model with the best cross-validated macro F1 is selected.
  * Held-out test-set metrics are reported for every model but are not used to
    choose between them.
  * If cross-validation is impossible (very rare classes) the selection falls
    back to test-set macro F1 and this is recorded in the metrics file.
"""
from __future__ import annotations

import json
import logging
import warnings
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import ExtraTreesClassifier, GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix, precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from .config import (
    CATEGORICAL_FEATURES, FEATURES, METRICS_PATH, MODEL_PATH, NUMERIC_FEATURES,
    RANDOM_STATE, TARGET,
)
from .data_loader import dataset_hash
from .preprocessing import build_preprocessor, dataset_summary, split_data

logger = logging.getLogger(__name__)

# scikit-learn >= 1.9 warns that SVC(probability=True) will change in 1.11;
# it still works, so keep the console quiet.
warnings.filterwarnings("ignore", category=FutureWarning, message=".*probability.*")


class ModelError(Exception):
    """Raised when a saved model cannot be loaded."""


class TrainingError(Exception):
    """Raised when no model could be trained."""


def get_models(n_train: int) -> dict:
    """The seven required classifiers (class weights used where supported)."""
    rs = RANDOM_STATE
    return {
        "Random Forest": RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=rs),
        "Decision Tree": DecisionTreeClassifier(class_weight="balanced", random_state=rs),
        "KNN": KNeighborsClassifier(n_neighbors=max(1, min(5, n_train))),
        "SVM": SVC(kernel="rbf", probability=True, class_weight="balanced", random_state=rs),
        "Logistic Regression": LogisticRegression(max_iter=2000, class_weight="balanced"),
        "Gradient Boosting": GradientBoostingClassifier(random_state=rs),
        "Extra Trees": ExtraTreesClassifier(n_estimators=300, class_weight="balanced", random_state=rs),
    }


def _make_pipeline(model) -> Pipeline:
    return Pipeline([("prep", build_preprocessor()), ("clf", model)])


def train_and_evaluate(df, progress=None) -> tuple[dict, dict]:
    """Train every model, evaluate it and select the best.

    Returns ``(bundle, metrics)``; ``bundle`` holds the fitted best pipeline and
    ``metrics`` is JSON-serialisable.
    """
    say = progress or (lambda msg: None)
    split = split_data(df)
    X_train, X_test = split["X_train"], split["X_test"]
    y_train, y_test = split["y_train"], split["y_test"]
    classes = sorted(df[TARGET].unique())

    min_count = int(y_train.value_counts().min())
    n_splits = min(5, min_count)
    cv = StratifiedKFold(n_splits, shuffle=True, random_state=RANDOM_STATE) if n_splits >= 2 else None

    results, fitted = {}, {}
    for name, model in get_models(len(X_train)).items():
        say(f"Training {name}...")
        try:
            pipe = _make_pipeline(model)
            cv_mean = cv_std = None
            if cv is not None:
                scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="f1_macro")
                cv_mean, cv_std = float(scores.mean()), float(scores.std())
            pipe.fit(X_train, y_train)
            y_pred = pipe.predict(X_test)
            p_m, r_m, f_m, _ = precision_recall_fscore_support(y_test, y_pred, average="macro", zero_division=0)
            p_w, r_w, f_w, _ = precision_recall_fscore_support(y_test, y_pred, average="weighted", zero_division=0)
            results[name] = {
                "accuracy": float(accuracy_score(y_test, y_pred)),
                "precision_macro": float(p_m), "recall_macro": float(r_m), "f1_macro": float(f_m),
                "precision_weighted": float(p_w), "recall_weighted": float(r_w), "f1_weighted": float(f_w),
                "cv_f1_macro_mean": cv_mean, "cv_f1_macro_std": cv_std,
                "supports_probability": hasattr(pipe, "predict_proba"),
                "classification_report": classification_report(
                    y_test, y_pred, labels=classes, output_dict=True, zero_division=0),
                "confusion_matrix": confusion_matrix(y_test, y_pred, labels=classes).tolist(),
            }
            fitted[name] = pipe
        except Exception as exc:  # one failing model must not stop the others
            logger.exception("Model %s failed", name)
            results[name] = {"error": str(exc)}

    if not fitted:
        raise TrainingError("No model could be trained. See logs/app.log for details.")

    use_cv = all(results[n]["cv_f1_macro_mean"] is not None for n in fitted)
    criterion = "cv_f1_macro_mean" if use_cv else "f1_macro"
    best = max(fitted, key=lambda n: (results[n][criterion], results[n]["f1_weighted"], results[n]["accuracy"]))
    say(f"Best model: {best}")

    importance = {}
    try:
        pi = permutation_importance(fitted[best], X_test, y_test, scoring="accuracy",
                                    n_repeats=20, random_state=RANDOM_STATE)
        importance = {f: {"mean": float(m), "std": float(s)}
                      for f, m, s in zip(FEATURES, pi.importances_mean, pi.importances_std)}
    except Exception:
        logger.exception("Permutation importance failed")

    metrics = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "sklearn_version": sklearn.__version__,
        "dataset_hash": None,
        "dataset_rows": int(len(df)),
        "dataset_summary": dataset_summary(df),
        "split": {"train_rows": int(len(X_train)), "test_rows": int(len(X_test)),
                  "stratified": split["stratified"], "cv_folds": n_splits if cv else 0},
        "classes": classes,
        "categories": {c: sorted(df[c].unique()) for c in CATEGORICAL_FEATURES},
        "numeric_ranges": {c: [float(df[c].min()), float(df[c].max())] for c in NUMERIC_FEATURES},
        "models": results,
        "best_model": best,
        "selection_criterion": criterion,
        "feature_importance": importance,
    }
    bundle = {"pipeline": fitted[best], "model_name": best, "classes": classes, "features": FEATURES}
    return bundle, metrics


def save_artifacts(bundle, metrics, model_path=MODEL_PATH, metrics_path=METRICS_PATH) -> None:
    """Persist the pipeline (Joblib) and evaluation results (JSON)."""
    model_path, metrics_path = Path(model_path), Path(metrics_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_path)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    logger.info("Saved model to %s and metrics to %s", model_path, metrics_path)


def load_artifacts(model_path=MODEL_PATH, metrics_path=METRICS_PATH) -> tuple[dict, dict]:
    """Load a saved model and metrics, raising ModelError on any problem."""
    try:
        bundle = joblib.load(model_path)
        metrics = json.loads(Path(metrics_path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ModelError("No saved model found.") from exc
    except Exception as exc:
        raise ModelError(f"Saved model could not be loaded: {exc}") from exc
    if not isinstance(bundle, dict) or "pipeline" not in bundle:
        raise ModelError("Saved model file has an unexpected format.")
    return bundle, metrics


def needs_retraining(metrics: dict, current_hash: str) -> bool:
    """True when the dataset or scikit-learn version differs from training time."""
    return (metrics.get("dataset_hash") != current_hash
            or metrics.get("sklearn_version") != sklearn.__version__)


def load_or_train(df, dataset_path, force=False, progress=None,
                  model_path=MODEL_PATH, metrics_path=METRICS_PATH):
    """Load the saved model if valid and current; otherwise retrain and save.

    Returns ``(bundle, metrics, trained_now)``.
    """
    current_hash = dataset_hash(dataset_path)
    if not force:
        try:
            bundle, metrics = load_artifacts(model_path, metrics_path)
            if not needs_retraining(metrics, current_hash):
                return bundle, metrics, False
            logger.info("Dataset or library version changed; retraining.")
        except ModelError as exc:
            logger.info("Training required: %s", exc)
    bundle, metrics = train_and_evaluate(df, progress)
    metrics["dataset_hash"] = current_hash
    save_artifacts(bundle, metrics, model_path, metrics_path)
    return bundle, metrics, True


def main() -> None:  # python -m src.train_model
    from .data_loader import DatasetError, load_dataset
    from .config import DATASET_PATH
    logging.basicConfig(level=logging.INFO)
    try:
        df, _ = load_dataset()
    except DatasetError as exc:
        print(exc)
        return
    _, metrics, _ = load_or_train(df, DATASET_PATH, force=True, progress=print)
    for name, m in metrics["models"].items():
        if "error" in m:
            print(f"{name}: FAILED - {m['error']}")
        else:
            print(f"{name}: accuracy={m['accuracy']:.3f} macroF1={m['f1_macro']:.3f}")
    print("Selected:", metrics["best_model"], "by", metrics["selection_criterion"])


if __name__ == "__main__":
    main()
