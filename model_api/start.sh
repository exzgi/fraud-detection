#!/bin/sh
# Model API başlangıç betiği.
# Model dosyası yoksa (ör. repo yeni klonlandığında) önce veriyi üretir ve modeli eğitir,
# böylece tüm sistem tek bir "docker compose up" komutuyla ayağa kalkar.
set -e
if [ ! -f models/fraud_model.joblib ]; then
  if [ ! -f data/transactions.csv ]; then
    echo "Veri bulunamadı, sentetik veri üretiliyor..."
    python data_generation/generate_transactions.py
  fi
  echo "Model bulunamadı, eğitiliyor (yaklaşık 1 dakika)..."
  python -m ml.train
fi
exec python -m uvicorn model_api.app:app --host 0.0.0.0 --port 8000
