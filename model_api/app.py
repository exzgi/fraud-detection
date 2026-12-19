"""
Model API (FastAPI) — EĞİTİM AMAÇLI PROTOTİP.

Bir işlemi alır, dolandırıcılık skorunu, kararı ve kararın nedenlerini döndürür.
Java backend (Adım 3) bu servise HTTP isteği gönderecek.

Yerelde çalıştırma (proje kök klasöründe):
    python -m uvicorn model_api.app:app --reload --port 8000
Sonra tarayıcıda: http://localhost:8000/docs
"""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Literal

import joblib
from fastapi import FastAPI
from pydantic import BaseModel, Field

from ml.explain import explain
from ml.features import features_from_transaction

MODEL_PATH = Path(os.getenv("MODEL_PATH", Path(__file__).resolve().parent.parent / "models" / "fraud_model.joblib"))
if not MODEL_PATH.exists():
    raise SystemExit(
        f"Model dosyası bulunamadı: {MODEL_PATH}\n"
        "Önce Jupyter'de notebooks/02_model_training.ipynb'yi çalıştırarak modeli eğit."
    )
bundle = joblib.load(MODEL_PATH)
# Tek tek gelen isteklerde paralel çalışma (n_jobs=-1) hızlandırmaz, aksine yavaşlatır.
if hasattr(bundle["model"], "named_steps") and hasattr(bundle["model"].named_steps.get("clf"), "n_jobs"):
    bundle["model"].named_steps["clf"].n_jobs = 1

app = FastAPI(
    title="Fraud Detection Model API (eğitim amaçlı prototip)",
    description="Sentetik veriyle eğitilmiş bir modelle işlem skorlar. Gerçek bir dolandırıcılık tespit sistemi değildir.",
    version="1.0.0",
)


class Transaction(BaseModel):
    transaction_id: str = Field(examples=["T0000001"])
    customer_id: str = Field(examples=["C00042"])
    timestamp: datetime = Field(examples=["2026-03-15T02:41:00"])
    amount: float = Field(gt=0, examples=[4850.0])
    merchant_category: str | None = Field(default=None, examples=["electronics"])
    transaction_type: Literal["PURCHASE", "ONLINE_PURCHASE", "TRANSFER", "WITHDRAWAL"] = Field(examples=["ONLINE_PURCHASE"])
    city: str = Field(examples=["Izmir"])
    home_city: str = Field(examples=["Istanbul"])
    account_age_days: int = Field(ge=0, examples=[820])
    # Müşteri geçmişinden hesaplanan bilgiler (Java backend veritabanından hesaplar)
    customer_avg_amount: float | None = Field(default=None, description="Müşterinin önceki işlemlerinin ortalama tutarı", examples=[310.0])
    is_new_device: bool = Field(default=False, examples=[True])
    seconds_since_last_tx: float | None = Field(default=None, description="Önceki işlemden bu yana geçen saniye", examples=[45000])
    tx_count_last_1h: int = Field(default=0, ge=0, examples=[0])
    amount_sum_last_24h: float = Field(default=0.0, ge=0, examples=[120.0])


class Reason(BaseModel):
    feature: str
    effect: float
    text: str


class Prediction(BaseModel):
    transaction_id: str
    fraud_score: float
    is_suspicious: bool
    threshold: float
    model_name: str
    reasons: list[Reason]


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": bundle["model_name"]}


@app.get("/model-info")
def model_info() -> dict:
    return {
        "model_name": bundle["model_name"],
        "threshold": bundle["threshold"],
        "trained_at": bundle["trained_at"],
        "features": bundle["numeric_features"] + bundle["categorical_features"],
    }


@app.post("/predict", response_model=Prediction)
def predict(tx: Transaction) -> Prediction:
    row = features_from_transaction(tx.model_dump(), bundle["global_median_amount"])
    score = float(bundle["model"].predict_proba(row)[:, 1][0])
    suspicious = score >= bundle["threshold"]
    reasons = explain(bundle, row) if suspicious else []
    return Prediction(
        transaction_id=tx.transaction_id,
        fraud_score=round(score, 4),
        is_suspicious=suspicious,
        threshold=round(bundle["threshold"], 4),
        model_name=bundle["model_name"],
        reasons=reasons,
    )
