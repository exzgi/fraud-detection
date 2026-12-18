"""
Veri temizleme ve özellik (feature) çıkarma fonksiyonları.

Notebook'ta, model eğitiminde ve ileride model API'sinde aynı kodun
kullanılması için ayrı bir modülde tutulur.

Önemli kural: Bir işlemin özellikleri yalnızca O İŞLEMDEN ÖNCEKİ bilgilerle
hesaplanır. Gelecekteki işlemlere bakmak "veri sızıntısı" (data leakage) olur
ve modelin gerçekte olduğundan iyi görünmesine yol açar.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Modelin kullanacağı sayısal ve kategorik özellikler
NUMERIC_FEATURES = [
    "amount_log",
    "amount_to_customer_avg",
    "hour",
    "is_night",
    "day_of_week",
    "is_other_city",
    "is_new_device",
    "seconds_since_last_tx",
    "tx_count_last_1h",
    "amount_sum_last_24h_log",
    "account_age_days",
]
CATEGORICAL_FEATURES = ["merchant_category", "transaction_type"]
TARGET = "is_fraud"


def load_raw(path) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["timestamp"])


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tekrar eden kayıtları atar, eksik değerleri doldurur. Bir rapor da döndürür."""
    report = {"rows_in": len(df)}
    report["duplicate_ids"] = int(df["transaction_id"].duplicated().sum())
    df = df.drop_duplicates(subset="transaction_id", keep="first").copy()

    report["missing_city"] = int(df["city"].isna().sum())
    report["missing_category"] = int(df["merchant_category"].isna().sum())
    # Şehir bilinmiyorsa "farklı şehir" olduğunu varsaymıyoruz: ev şehriyle dolduruyoruz.
    df["city"] = df["city"].fillna(df["home_city"])
    df["merchant_category"] = df["merchant_category"].fillna("unknown")

    report["non_positive_amount"] = int((df["amount"] <= 0).sum())
    df = df[df["amount"] > 0]

    df = df.sort_values(["timestamp", "transaction_id"]).reset_index(drop=True)
    report["rows_out"] = len(df)
    return df, report


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Davranışsal özellikleri ekler. Girdi temizlenmiş ve zamana göre sıralı olmalıdır."""
    df = df.sort_values(["customer_id", "timestamp", "transaction_id"]).copy()
    g = df.groupby("customer_id", sort=False)

    df["amount_log"] = np.log1p(df["amount"])
    df["hour"] = df["timestamp"].dt.hour
    df["is_night"] = df["hour"].between(0, 5).astype(int)
    df["day_of_week"] = df["timestamp"].dt.dayofweek
    df["is_other_city"] = (df["city"] != df["home_city"]).astype(int)

    # Müşterinin GEÇMİŞ işlemlerinin ortalamasına göre bu işlem kaç kat büyük?
    past_mean = g["amount"].transform(lambda s: s.shift().expanding().mean())
    global_median = df["amount"].median()
    df["amount_to_customer_avg"] = df["amount"] / past_mean.fillna(global_median)

    # Cihaz bu müşteri için ilk kez mi görülüyor?
    df["is_new_device"] = (~df.duplicated(subset=["customer_id", "device_id"], keep="first")).astype(int)

    # Bir önceki işlemden bu yana geçen süre (saniye). İlk işlem için 30 gün varsayılır.
    delta = g["timestamp"].diff().dt.total_seconds()
    df["seconds_since_last_tx"] = delta.fillna(30 * 24 * 3600)

    # Son 1 saatteki işlem sayısı ve son 24 saatteki toplam tutar (bu işlem hariç)
    df = df.set_index("timestamp")
    g = df.groupby("customer_id", sort=False)
    df["tx_count_last_1h"] = g["amount"].transform(lambda s: s.rolling("1h").count()) - 1
    sum_24h = g["amount"].transform(lambda s: s.rolling("24h").sum()) - df["amount"]
    df["amount_sum_last_24h_log"] = np.log1p(sum_24h.clip(lower=0))
    df = df.reset_index()

    return df.sort_values(["timestamp", "transaction_id"]).reset_index(drop=True)


def features_from_transaction(tx: dict, global_median_amount: float) -> pd.DataFrame:
    """Tek bir işlemi (API isteği) modelin beklediği tek satırlık DataFrame'e çevirir.

    `add_features` ile AYNI hesaplamaları yapar; farkı, müşteri geçmişinden gelen
    bilgileri (ortalama tutar, son işlem zamanı vb.) hazır olarak almasıdır.
    Bu bilgileri Java backend veritabanından hesaplayıp gönderir.
    """
    ts = pd.Timestamp(tx["timestamp"])
    amount = float(tx["amount"])
    avg = tx.get("customer_avg_amount") or global_median_amount
    since = tx.get("seconds_since_last_tx")
    row = {
        "amount_log": np.log1p(amount),
        "amount_to_customer_avg": amount / avg,
        "hour": ts.hour,
        "is_night": int(0 <= ts.hour <= 5),
        "day_of_week": ts.dayofweek,
        "is_other_city": int(tx["city"] != tx["home_city"]),
        "is_new_device": int(bool(tx.get("is_new_device", False))),
        "seconds_since_last_tx": float(since) if since is not None else 30 * 24 * 3600.0,
        "tx_count_last_1h": int(tx.get("tx_count_last_1h") or 0),
        "amount_sum_last_24h_log": np.log1p(float(tx.get("amount_sum_last_24h") or 0.0)),
        "account_age_days": int(tx["account_age_days"]),
        "merchant_category": tx.get("merchant_category") or "unknown",
        "transaction_type": tx["transaction_type"],
    }
    return pd.DataFrame([row])[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
