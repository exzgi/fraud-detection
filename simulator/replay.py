"""
İşlem simülatörü — sentetik veriyi backend'e gönderir.

1. Müşterileri backend'e kaydeder.
2. Son N gün HARİÇ tüm işlemleri "geçmiş" olarak skorlamadan yükler.
   (Model, müşterinin geçmiş davranışına bakarak karar verdiği için bu gerekli.)
3. Son N günün işlemlerini sırayla tek tek gönderir. Backend her birini model API'sine
   skorlatır ve sonucu veritabanına kaydeder, yani gerçek zamanlı bir akışı taklit eder.

Jupyter terminalinden çalıştır (proje kök klasöründe):
    python simulator/replay.py
    python simulator/replay.py --live-days 2
    python simulator/replay.py --live-limit 300      # hızlı deneme için sadece 300 canlı işlem

Tekrar çalıştırmak güvenlidir: zaten kayıtlı işlemler atlanır.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT))
from ml.features import clean, load_raw  # noqa: E402

DATA_START = pd.Timestamp("2026-01-01")  # generate_transactions.py'deki başlangıç tarihi


def call(base_url: str, method: str, path: str, body=None) -> tuple[int, dict | None]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(base_url + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, json.loads(resp.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")


def wait_for_backend(base_url: str, seconds: int = 120) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            status, _ = call(base_url, "GET", "/actuator/health")
            if status == 200:
                return
        except (urllib.error.URLError, ConnectionError):
            pass
        print("Backend bekleniyor...")
        time.sleep(3)
    raise SystemExit(f"Backend'e ulaşılamadı: {base_url}. 'docker compose up' çalışıyor mu?")


def to_request(row) -> dict:
    return {
        "transactionId": row.transaction_id,
        "customerId": row.customer_id,
        "timestamp": row.timestamp.isoformat(),
        "amount": float(row.amount),
        "merchantCategory": row.merchant_category,
        "transactionType": row.transaction_type,
        "city": row.city,
        "deviceId": row.device_id,
        "actualFraud": bool(row.is_fraud),  # sadece simülasyon: gerçek etiket
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Sentetik işlemleri backend'e gönderir.")
    parser.add_argument("--backend-url", default=os.getenv("BACKEND_URL", "http://localhost:8080"))
    parser.add_argument("--live-days", type=float, default=1.0, help="Canlı skorlanacak son gün sayısı")
    parser.add_argument("--live-limit", type=int, default=None, help="En fazla bu kadar canlı işlem gönder")
    args = parser.parse_args()
    base = args.backend_url.rstrip("/")

    wait_for_backend(base)

    # 1) Müşteriler
    customers = pd.read_csv(ROOT / "data" / "customers.csv")
    payload = [{
        "customerId": c.customer_id,
        "homeCity": c.home_city,
        "accountOpenedOn": (DATA_START - pd.Timedelta(days=int(c.account_age_days))).date().isoformat(),
    } for c in customers.itertuples()]
    for i in range(0, len(payload), 500):
        status, body = call(base, "POST", "/api/customers", payload[i:i + 500])
        if status != 200:
            raise SystemExit(f"Müşteri kaydı başarısız ({status}): {body}")
    print(f"{len(payload):,} müşteri kaydedildi.")

    # 2) Geçmiş işlemler
    df, _ = clean(load_raw(ROOT / "data" / "transactions.csv"))
    cutoff = df["timestamp"].max() - pd.Timedelta(days=args.live_days)
    history, live = df[df["timestamp"] < cutoff], df[df["timestamp"] >= cutoff]
    inserted = 0
    for i in range(0, len(history), 5000):
        chunk = [to_request(r) for r in history.iloc[i:i + 5000].itertuples()]
        status, body = call(base, "POST", "/api/transactions/import", chunk)
        if status != 200:
            raise SystemExit(f"Geçmiş yükleme başarısız ({status}): {body}")
        inserted += body["inserted"]
        print(f"\rGeçmiş yükleniyor: {min(i + 5000, len(history)):,}/{len(history):,}", end="")
    print(f"\nGeçmiş: {len(history):,} işlem ({inserted:,} yeni eklendi, {cutoff:%Y-%m-%d %H:%M} öncesi).")

    # 3) Canlı akış
    if args.live_limit:
        live = live.head(args.live_limit)
    scored = suspicious = skipped = 0
    started = time.time()
    for n, row in enumerate(live.itertuples(), start=1):
        status, body = call(base, "POST", "/api/transactions", to_request(row))
        if status == 201:
            scored += 1
            suspicious += int(body["suspicious"])
        elif status == 409:
            skipped += 1
        else:
            raise SystemExit(f"\nİşlem gönderilemedi ({status}): {body}")
        if n % 50 == 0 or n == len(live):
            rate = n / (time.time() - started)
            print(f"\rCanlı: {n:,}/{len(live):,} | şüpheli: {suspicious} | {rate:.0f} işlem/sn", end="")
    print(f"\nCanlı akış bitti: {scored:,} skorlandı, {suspicious} şüpheli, {skipped:,} zaten kayıtlıydı.")

    _, stats = call(base, "GET", "/api/stats")
    print("\nÖzet (/api/stats):")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
