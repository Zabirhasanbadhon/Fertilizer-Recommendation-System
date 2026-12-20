<div align="center">

# 🌱 Fertilizer Recommendation System


<strong>Machine Learning-Based Fertilizer Classification Desktop Application</strong>



<img src="https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white" />
<img src="https://img.shields.io/badge/GUI-Tkinter-orange" />
<img src="https://img.shields.io/badge/ML-scikit--learn-F7931E?logo=scikitlearn&logoColor=white" />
<img src="https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white" />
<img src="https://img.shields.io/badge/Reports-PDF%20%7C%20CSV-red" />


</div>

---

## 📌 Overview

The **Fertilizer Recommendation System** is a Python-based desktop application that uses machine learning to predict a suitable fertilizer class based on soil conditions, environmental measurements, and crop information.

Built with **Python, Tkinter, and scikit-learn**, the application provides an interactive interface for analyzing soil-related inputs, generating fertilizer recommendations, comparing machine learning models, and tracking prediction history.

The system considers the following input parameters:

- Nitrogen (N)
- Phosphorus (P)
- Potassium (K)
- Temperature
- Humidity
- Soil Moisture
- Soil Type
- Crop Type

The application also includes soil analysis, performance evaluation, interactive analytics, SQLite prediction history, and PDF/CSV reporting.

> ⚠️ **Agricultural Disclaimer**
>
> This application is an agricultural decision-support and educational tool. It is **not a replacement for laboratory soil testing or advice from a qualified agronomist**.
>
> Predictions should always be checked against local soil-test results and qualified agricultural guidance.
>
> The system predicts fertilizer classes only. It does not provide fertilizer application rates, guarantee effectiveness, or make crop-yield claims.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 📊 Dashboard | Prediction count, crop and fertilizer statistics, best model, accuracy, and recent predictions |
| 🌱 Fertilizer Recommendation | Predicts a suitable fertilizer class using soil nutrients, environmental conditions, soil type, and crop type |
| 🧪 Input Validation | Dropdown selections, measurement units, and dataset-based range validation |
| 🎯 Top-3 Recommendations | Displays the top three predicted classes and model confidence when probability estimates are supported |
| 🔬 Soil Analysis | Compares measured values with dataset context without inventing NPK thresholds |
| 🗂️ Prediction History | SQLite-powered search, filtering, record deletion, clearing with confirmation, and CSV export |
| 🤖 Model Performance | Evaluation of seven machine learning algorithms |
| 📈 Analytics Dashboard | Seven Matplotlib charts based on actual dataset, prediction history, and model metrics |
| 📄 PDF Reports | Generate downloadable PDF reports using ReportLab |
| 📑 CSV Exports | Export prediction history and model comparison results |
| 🧾 Fertilizer Reference | General fertilizer composition information kept separate from ML predictions |
| 🛡️ Error Handling | Handles missing datasets, missing models, invalid input, database errors, and export failures |

---

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.10+ | Core programming language |
| Tkinter | Desktop graphical user interface |
| Pandas | Dataset loading and manipulation |
| NumPy | Numerical computation |
| scikit-learn | Machine learning and model evaluation |
| Matplotlib | Analytics and visualization |
| Pillow | Image and icon handling |
| Joblib | Machine learning model serialization |
| ReportLab | PDF report generation |
| SQLite3 | Local prediction history database |

---

## 🌿 Input Parameters

The application uses eight input parameters to predict a fertilizer class.

| Parameter | Description |
|---|---|
| Nitrogen (N) | Nitrogen measurement in the soil |
| Phosphorus (P) | Phosphorus measurement in the soil |
| Potassium (K) | Potassium measurement in the soil |
| Temperature | Environmental temperature |
| Humidity | Environmental humidity |
| Soil Moisture | Soil moisture measurement |
| Soil Type | Selected soil category |
| Crop Type | Selected crop category |

Input validation uses dataset-based ranges. The application does not introduce unsupported universal nutrient thresholds.

---

## 🔄 System Workflow

```text
        User Input
            │
            ▼
  Soil & Environmental Data
            │
            ▼
      Input Validation
            │
            ▼
   Feature Preprocessing
            │
            ▼
   Trained ML Classifier
            │
            ▼
  Fertilizer Classification
            │
            ▼
      Top-3 Predictions
            │
            ▼
  Fertilizer Reference Info
            │
            ▼
   Save Prediction to SQLite
            │
            ▼
    Analytics & Reports
```

---

## 🤖 Machine Learning Methodology

The system compares seven machine learning algorithms to identify a suitable fertilizer classification model.

### Algorithms Used

1. Random Forest
2. Decision Tree
3. K-Nearest Neighbors (KNN)
4. Support Vector Machine (SVM)
5. Logistic Regression
6. Gradient Boosting
7. Extra Trees

### Data Preprocessing

The application uses a scikit-learn `Pipeline` and `ColumnTransformer` to keep preprocessing consistent and prevent data leakage.

**Numerical features:**
- Standardization using feature scaling.

**Categorical features:**
- One-hot encoding.

All preprocessing steps are fitted on training data only.

### Training Configuration

| Parameter | Configuration |
|---|---|
| Train/Test Split | 80/20 |
| Random State | 42 |
| Data Splitting | Stratified when class counts allow |
| Cross-Validation | Stratified cross-validation |
| Model Selection Metric | Macro F1-score |
| Class Imbalance | Class weights where supported |
| Resampling | Not applied |
| Model Serialization | Joblib |

### Model Selection Strategy

The best model is selected using **macro F1-score** from cross-validation on the training split.

```text
Training Dataset
       │
       ▼
  80/20 Split
       │
       ├───────────────┐
       ▼               ▼
 Training Data     Test Data
       │               │
       ▼               │
 Cross-Validation      │
       │               │
       ▼               │
  Macro F1 Score       │
       │               │
       ▼               │
  Best Model           │
       │               │
       └───────┬───────┘
               ▼
       Final Test Evaluation
```

The held-out test set is used only for reporting model performance, not for model selection.

If cross-validation is impossible because of very rare classes, the application falls back to test macro F1 and records this in:

```text
models/model_metrics.json
```

### Evaluation Metrics

The application reports:

- Accuracy
- Macro Precision
- Weighted Precision
- Macro Recall
- Weighted Recall
- Macro F1-score
- Weighted F1-score
- Classification Report
- Confusion Matrix

**Important:** Test-set performance does not guarantee the same performance across every farm, crop, or soil condition.

---

## 📁 Project Structure

```text
Fertilizer_Recommendation_System/
│
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── dataset/
│   └── fertilizer_dataset.csv
│
├── models/
│   ├── fertilizer_model.pkl
│   └── model_metrics.json
│
├── database/
│   └── fertilizer_history.db
│
├── src/
│   ├── config.py
│   ├── data_loader.py
│   ├── preprocessing.py
│   ├── train_model.py
│   ├── prediction.py
│   ├── recommendation_engine.py
│   ├── fertilizer_info.py
│   ├── database.py
│   ├── analytics.py
│   ├── report_generator.py
│   ├── validation.py
│   └── services/
│
├── gui/
│   ├── app.py
│   ├── dashboard.py
│   ├── recommendation_page.py
│   ├── soil_analysis_page.py
│   ├── history_page.py
│   ├── model_performance_page.py
│   ├── analytics_page.py
│   ├── reports_page.py
│   ├── settings_page.py
│   ├── about_page.py
│   ├── styles.py
│   └── widgets/
│
├── assets/
│   └── icon.png
│
├── reports/
│   └── Generated PDF and CSV reports
│
├── logs/
│   └── app.log
│
└── tests/
    ├── Validation tests
    ├── Preprocessing tests
    ├── Prediction and training tests
    └── Database tests
```

## 🛡️ Error Handling & Reliability

The application includes error handling for common operational problems.

| Situation | Handling |
|---|---|
| Missing Dataset | Displays an informative error |
| Missing Model | Initiates the model training workflow |
| Invalid Input | Shows validation feedback |
| Database Error | Handles the error without crashing |
| Export Failure | Reports the export problem |
| Training Error | Records the error for troubleshooting |

Application logs are stored in:

```text
logs/app.log
```

---

## ⚠️ Important Limitations

- Recommendations are generated from a statistical model trained on a limited public dataset.
- The model predicts fertilizer classes, not exact fertilizer quantities.
- The application does not provide dosage or application timing.
- Dataset-based ranges are not universal agricultural standards.
- Model performance may differ across farms, locations, seasons, and soil conditions.
- Global feature importance does not explain an individual prediction.
- Fertilizer reference information should be checked against current official publications.
- Predictions do not guarantee fertilizer effectiveness or increased crop yield.

Always use local soil-test results and consult a qualified agricultural extension officer before applying fertilizer.

---

## 🔮 Future Improvements

- [ ] Integrate larger and locally collected agricultural datasets.
- [ ] Add crop-specific nutrient requirement tables from verified sources.
- [ ] Add per-prediction explanations using SHAP.
- [ ] Improve model probability calibration.
- [ ] Add a Bengali-language interface.
- [ ] Add more regional soil and crop categories.
- [ ] Package the application as a Windows `.exe`.
- [ ] Expand agricultural reference information using verified publications.

---

## 👨‍💻 Developer

<p align="center">
  <b>Zabir Hasan</b>
  <br />
  Python Developer | Machine Learning Enthusiast
  <br />
  🌐 <a href="https://www.zabirhasan.com">www.zabirhasan.com</a>
</p>
