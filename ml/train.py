"""
Model eğitimi, değerlendirme ve kaydetme.

Komut satırından tek seferde model üretmek için (proje kök klasöründe):
    python -m ml.train

Notebook (notebooks/02_model_training.ipynb) aynı fonksiyonları kullanır ve
sonuçları grafiklerle açıklar.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_curve, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, TARGET, add_features, clean, load_raw

ROOT = Path(__file__).resolve().parent.parent
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Eşik seçimi kuralı: normal işlemlerin en fazla %0.5'i yanlışlıkla işaretlensin
# (yanlış pozitif oranı, FPR <= 0.005). Bu sınır içinde recall'u en yüksek eşiği seçiyoruz.
MAX_FALSE_POSITIVE_RATE = 0.005


def load_features(path: Path | None = None) -> pd.DataFrame:
    """Adım 1'in ürettiği features.csv'yi okur; yoksa ham veriden yeniden üretir."""
    path = path or ROOT / "data" / "features.csv"
    if path.exists():
        return pd.read_csv(path, parse_dates=["timestamp"])
    df, _ = clean(load_raw(ROOT / "data" / "transactions.csv"))
    return add_features(df)


def time_split(df: pd.DataFrame, test_days: int = 20) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Zamana göre ayırır: son `test_days` gün test, öncesi eğitim.

    Rastgele ayırma yerine bunu kullanıyoruz çünkü gerçekte model geçmiş veriyle
    eğitilip GELECEKTEKİ işlemlerde kullanılır.
    """
    cutoff = df["timestamp"].max().normalize() - pd.Timedelta(days=test_days)
    return df[df["timestamp"] < cutoff].copy(), df[df["timestamp"] >= cutoff].copy()


def _preprocessor(scale: bool) -> ColumnTransformer:
    num = StandardScaler() if scale else "passthrough"
    return ColumnTransformer([
        ("num", num, NUMERIC_FEATURES),
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
    ])


def build_models(random_state: int = 42) -> dict[str, Pipeline]:
    """Karşılaştırılacak gözetimli modeller.

    class_weight="balanced": az görülen sınıfın (dolandırıcılık) hatalarını daha
    ağır cezalandırır; dengesiz veride en basit ve etkili yöntemlerden biri.
    """
    return {
        "Logistic Regression": Pipeline([
            ("prep", _preprocessor(scale=True)),
            ("clf", LogisticRegression(class_weight="balanced", max_iter=2000)),
        ]),
        "Random Forest": Pipeline([
            ("prep", _preprocessor(scale=False)),
            ("clf", RandomForestClassifier(
                n_estimators=200, min_samples_leaf=5, class_weight="balanced_subsample",
                n_jobs=-1, random_state=random_state)),
        ]),
        "Gradient Boosting": Pipeline([
            ("prep", _preprocessor(scale=False)),
            ("clf", HistGradientBoostingClassifier(
                max_iter=300, learning_rate=0.05, class_weight="balanced", random_state=random_state)),
        ]),
    }


def isolation_forest_scores(train: pd.DataFrame, test: pd.DataFrame, random_state: int = 42) -> np.ndarray:
    """Gözetimsiz anomali tespiti: etiket KULLANMADAN, 'sıra dışı' işlemleri bulur.

    Gerçek hayatta etiketli dolandırıcılık verisi az olduğunda başvurulan yöntemdir.
    Skor ne kadar yüksekse işlem o kadar anormal.
    """
    model = Pipeline([
        ("prep", _preprocessor(scale=True)),
        ("iso", IsolationForest(n_estimators=200, contamination="auto", random_state=random_state, n_jobs=-1)),
    ])
    model.fit(train[FEATURES])
    return -model.score_samples(test[FEATURES])


def threshold_for_max_fpr(y_true, scores, max_fpr: float = MAX_FALSE_POSITIVE_RATE) -> float:
    """Yanlış pozitif oranı max_fpr'ı aşmayan en düşük eşiği döndürür."""
    negatives = np.sort(np.asarray(scores)[np.asarray(y_true) == 0])
    k = int(np.floor(max_fpr * len(negatives)))
    # Eşiğin üstünde en fazla k normal işlem kalmalı
    return float(np.nextafter(negatives[-(k + 1)], np.inf))


def evaluate(y_true, scores, threshold: float) -> dict:
    y_true = np.asarray(y_true)
    y_pred = (np.asarray(scores) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "PR-AUC": average_precision_score(y_true, scores),
        "ROC-AUC": roc_auc_score(y_true, scores),
        "threshold": threshold,
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "false_positive_rate": fp / (fp + tn),
        "TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn),
    }


def compare_models(train: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, dict, dict]:
    """Tüm modelleri eğitir; sonuç tablosu, eğitilmiş modeller ve test skorlarını döndürür.

    Eşik, eğitim verisinin son kısmında (validation) seçilir; test verisi sadece
    son ölçüm için kullanılır. Böylece test sonuçları iyimser olmaz.
    """
    fit_part, val_part = time_split(train, test_days=15)
    results, fitted, test_scores = [], {}, {}
    for name, model in build_models().items():
        model.fit(fit_part[FEATURES], fit_part[TARGET])
        thr = threshold_for_max_fpr(val_part[TARGET], model.predict_proba(val_part[FEATURES])[:, 1])
        model.fit(train[FEATURES], train[TARGET])  # eşik seçildi, şimdi tüm eğitim verisiyle yeniden eğit
        scores = model.predict_proba(test[FEATURES])[:, 1]
        results.append({"model": name, **evaluate(test[TARGET], scores, thr)})
        fitted[name], test_scores[name] = model, scores

    iso_val = isolation_forest_scores(fit_part, val_part)
    thr = threshold_for_max_fpr(val_part[TARGET], iso_val)
    iso_test = isolation_forest_scores(train, test)
    results.append({"model": "Isolation Forest (gözetimsiz)", **evaluate(test[TARGET], iso_test, thr)})
    test_scores["Isolation Forest (gözetimsiz)"] = iso_test

    table = pd.DataFrame(results).set_index("model").sort_values("PR-AUC", ascending=False)
    return table, fitted, test_scores


def save_model(model: Pipeline, name: str, metrics: dict, reference: pd.DataFrame,
               out_dir: Path | None = None) -> Path:
    """Modeli ve API'nin ihtiyaç duyduğu bilgileri (eşik, özellik listesi, referans değerler) kaydeder."""
    out_dir = out_dir or ROOT / "models"
    out_dir.mkdir(parents=True, exist_ok=True)
    normal = reference[reference[TARGET] == 0]
    bundle = {
        "model": model,
        "model_name": name,
        "threshold": metrics["threshold"],
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        # Açıklama için "tipik normal işlem" değerleri (bkz. ml/explain.py)
        "normal_reference": normal[NUMERIC_FEATURES].median().to_dict(),
        # Geçmişi olmayan müşteri için tutar oranında kullanılan genel medyan tutar
        "global_median_amount": float(np.expm1(reference["amount_log"]).median()),
        "sklearn_version": sklearn.__version__,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    path = out_dir / "fraud_model.joblib"
    joblib.dump(bundle, path)
    meta = {k: v for k, v in bundle.items() if k != "model"}
    meta["test_metrics"] = {k: (float(v) if isinstance(v, (float, np.floating)) else v) for k, v in metrics.items()}
    (out_dir / "model_info.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main() -> None:
    df = load_features()
    train, test = time_split(df)
    print(f"Eğitim: {len(train):,} işlem | Test: {len(test):,} işlem")
    table, fitted, _ = compare_models(train, test)
    with pd.option_context("display.float_format", "{:.4f}".format, "display.width", 200):
        print(table)
    best = next(m for m in table.index if m in fitted)
    path = save_model(fitted[best], best, table.loc[best].to_dict(), train)
    print(f"\nEn iyi model: {best} -> {path}")


if __name__ == "__main__":
    main()
