"""
Sentetik finansal işlem veri seti üretici.

EĞİTİM AMAÇLIDIR: Bu veriler tamamen yapay olarak üretilir ve gerçek
bir bankanın ya da kişinin işlemlerini temsil etmez.

Üretilen dolandırıcılık senaryoları:
  - account_takeover : Hesap ele geçirme. Yeni cihaz, farklı şehir,
                       çoğunlukla gece saatleri, yüksek tutar.
  - card_testing     : Kart testi. Kısa sürede art arda birkaç küçük online
                       işlem, ardından yüksek tutarlı bir işlem.
  - unusual_amount   : Müşterinin alışkanlığına göre olağan dışı yüksek tutar.
  - rapid_transfers  : Kısa sürede peş peşe yüksek tutarlı para transferleri.

Gerçekçilik için bilinçli olarak "gürültü" de eklenir:
  - Bazı normal işlemler de gece, yeni cihazdan ya da farklı şehirden yapılır
    (yanlış pozitif riskini görebilmek için).
  - Az sayıda eksik değer ve tekrar eden satır eklenir (temizleme pratiği için).

Kullanım:
    python data_generation/generate_transactions.py
    python data_generation/generate_transactions.py --customers 3000 --days 120 --seed 7
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

CITIES = [
    "Istanbul", "Ankara", "Izmir", "Bursa", "Antalya", "Adana",
    "Konya", "Gaziantep", "Kayseri", "Eskisehir", "Trabzon", "Samsun",
]
CITY_WEIGHTS = np.array([30, 12, 10, 7, 6, 5, 5, 4, 4, 4, 3, 3], dtype=float)

MERCHANT_CATEGORIES = {
    # kategori: (göreli sıklık, tutar çarpanı)
    "grocery": (30, 0.6),
    "restaurant": (18, 0.8),
    "transport": (12, 0.4),
    "clothing": (8, 1.5),
    "electronics": (4, 4.0),
    "online_retail": (12, 1.2),
    "utilities": (6, 1.3),
    "entertainment": (6, 0.9),
    "travel": (2, 5.0),
    "jewelry": (2, 6.0),
}

TRANSACTION_TYPES = ["PURCHASE", "ONLINE_PURCHASE", "TRANSFER", "WITHDRAWAL"]


def build_customers(rng: np.random.Generator, n_customers: int) -> pd.DataFrame:
    """Her müşteri için davranış profili oluşturur."""
    ids = [f"C{i:05d}" for i in range(1, n_customers + 1)]
    home_city = rng.choice(CITIES, size=n_customers, p=CITY_WEIGHTS / CITY_WEIGHTS.sum())
    # Tipik harcama tutarı (TL), log-normal: çoğu müşteri düşük, az sayıda yüksek
    avg_amount = np.round(rng.lognormal(mean=5.3, sigma=0.6, size=n_customers), 2)
    # Günlük ortalama işlem sayısı
    daily_rate = np.round(rng.gamma(shape=2.0, scale=0.6, size=n_customers) + 0.2, 3)
    # Müşterinin en aktif olduğu saat (gündüz/akşam ağırlıklı)
    peak_hour = np.clip(rng.normal(15, 3.5, size=n_customers), 8, 22).round().astype(int)
    account_age_days = rng.integers(30, 3650, size=n_customers)
    n_devices = rng.choice([1, 2, 3], size=n_customers, p=[0.6, 0.3, 0.1])
    return pd.DataFrame({
        "customer_id": ids,
        "home_city": home_city,
        "avg_amount": avg_amount,
        "daily_rate": daily_rate,
        "peak_hour": peak_hour,
        "account_age_days": account_age_days,
        "n_devices": n_devices,
    })


def _device_ids(customer_id: str, n: int) -> list[str]:
    return [f"D{customer_id[1:]}_{k}" for k in range(n)]


def _random_new_device(rng: np.random.Generator) -> str:
    return f"DX{rng.integers(10**6, 10**7)}"


def _pick_category(rng: np.random.Generator) -> tuple[str, float]:
    names = list(MERCHANT_CATEGORIES)
    weights = np.array([MERCHANT_CATEGORIES[n][0] for n in names], dtype=float)
    name = rng.choice(names, p=weights / weights.sum())
    return name, MERCHANT_CATEGORIES[name][1]


def generate_normal(rng, customers: pd.DataFrame, start: pd.Timestamp, days: int) -> list[dict]:
    rows: list[dict] = []
    for c in customers.itertuples(index=False):
        n_tx = rng.poisson(c.daily_rate * days)
        if n_tx == 0:
            continue
        devices = _device_ids(c.customer_id, c.n_devices)
        day_offsets = rng.integers(0, days, size=n_tx)
        hours = np.clip(rng.normal(c.peak_hour, 3.0, size=n_tx), 0, 23.99)
        for d, h in zip(day_offsets, hours):
            ts = start + pd.Timedelta(days=int(d), hours=float(h)) + pd.Timedelta(seconds=int(rng.integers(0, 3600)))
            category, mult = _pick_category(rng)
            tx_type = rng.choice(TRANSACTION_TYPES, p=[0.55, 0.25, 0.12, 0.08])
            if tx_type == "ONLINE_PURCHASE":
                category = "online_retail" if rng.random() < 0.5 else category
            amount = c.avg_amount * mult * rng.lognormal(0, 0.5)
            if tx_type == "TRANSFER":
                amount *= rng.uniform(1.5, 4)
            device = devices[rng.integers(0, len(devices))]
            city = c.home_city
            # Gürültü: normal ama "şüpheli görünen" davranışlar
            if rng.random() < 0.02:  # seyahat
                city = rng.choice([x for x in CITIES if x != c.home_city])
            if rng.random() < 0.01:  # yeni telefon vb.
                device = _random_new_device(rng)
            rows.append(_row(c, ts, amount, category, tx_type, city, device, False, "none"))
    return rows


def _row(c, ts, amount, category, tx_type, city, device, is_fraud, scenario) -> dict:
    return {
        "customer_id": c.customer_id,
        "timestamp": ts,
        "amount": round(float(max(amount, 1.0)), 2),
        "merchant_category": category,
        "transaction_type": tx_type,
        "city": city,
        "home_city": c.home_city,
        "device_id": device,
        "account_age_days": int(c.account_age_days),
        "is_fraud": int(is_fraud),
        "fraud_scenario": scenario,
    }


def _night_time(rng, day_start: pd.Timestamp) -> pd.Timestamp:
    return day_start + pd.Timedelta(hours=float(rng.uniform(0, 5.5)))


def generate_fraud(rng, customers: pd.DataFrame, start: pd.Timestamp, days: int, n_events: int) -> list[dict]:
    rows: list[dict] = []
    scenarios = ["account_takeover", "card_testing", "unusual_amount", "rapid_transfers"]
    probs = [0.35, 0.2, 0.3, 0.15]
    victims = customers.sample(n=n_events, replace=True, random_state=int(rng.integers(0, 2**31)))
    for c in victims.itertuples(index=False):
        scenario = rng.choice(scenarios, p=probs)
        day_start = start + pd.Timedelta(days=int(rng.integers(0, days)))
        other_city = rng.choice([x for x in CITIES if x != c.home_city])
        own_device = _device_ids(c.customer_id, c.n_devices)[0]

        if scenario == "account_takeover":
            device = _random_new_device(rng)
            ts = _night_time(rng, day_start) if rng.random() < 0.7 else day_start + pd.Timedelta(hours=float(rng.uniform(8, 23)))
            for _ in range(rng.integers(1, 4)):
                category = rng.choice(["electronics", "jewelry", "online_retail", "travel"])
                tx_type = rng.choice(["ONLINE_PURCHASE", "TRANSFER"], p=[0.6, 0.4])
                amount = c.avg_amount * rng.uniform(5, 20)
                rows.append(_row(c, ts, amount, category, tx_type, other_city, device, True, scenario))
                ts += pd.Timedelta(minutes=float(rng.uniform(2, 40)))

        elif scenario == "card_testing":
            device = _random_new_device(rng) if rng.random() < 0.6 else own_device
            ts = day_start + pd.Timedelta(hours=float(rng.uniform(0, 24)))
            for _ in range(rng.integers(3, 7)):
                amount = rng.uniform(1, 15)
                rows.append(_row(c, ts, amount, "online_retail", "ONLINE_PURCHASE", c.home_city, device, True, scenario))
                ts += pd.Timedelta(seconds=float(rng.uniform(20, 300)))
            amount = c.avg_amount * rng.uniform(6, 15)
            rows.append(_row(c, ts, amount, rng.choice(["electronics", "jewelry"]), "ONLINE_PURCHASE", c.home_city, device, True, scenario))

        elif scenario == "unusual_amount":
            ts = day_start + pd.Timedelta(hours=float(rng.uniform(0, 24)))
            category = rng.choice(["electronics", "jewelry", "travel", "clothing"])
            amount = c.avg_amount * rng.uniform(8, 30)
            city = other_city if rng.random() < 0.4 else c.home_city
            rows.append(_row(c, ts, amount, category, "PURCHASE", city, own_device, True, scenario))

        else:  # rapid_transfers
            device = _random_new_device(rng) if rng.random() < 0.5 else own_device
            ts = _night_time(rng, day_start) if rng.random() < 0.5 else day_start + pd.Timedelta(hours=float(rng.uniform(8, 23)))
            for _ in range(rng.integers(2, 5)):
                amount = c.avg_amount * rng.uniform(4, 12)
                rows.append(_row(c, ts, amount, "utilities", "TRANSFER", c.home_city, device, True, scenario))
                ts += pd.Timedelta(minutes=float(rng.uniform(1, 15)))
    return rows


def add_dirty_data(rng, df: pd.DataFrame) -> pd.DataFrame:
    """Temizleme adımında pratik yapmak için az miktarda kirli veri ekler."""
    df = df.copy()
    n = len(df)
    # %0.5 eksik şehir, %0.3 eksik kategori
    df.loc[rng.choice(n, size=int(n * 0.005), replace=False), "city"] = np.nan
    df.loc[rng.choice(n, size=int(n * 0.003), replace=False), "merchant_category"] = np.nan
    # %0.2 tekrar eden satır (aynı transaction_id ile, sisteme iki kez düşmüş kayıt)
    dup = df.sample(n=int(n * 0.002), random_state=int(rng.integers(0, 2**31)))
    df = pd.concat([df, dup], ignore_index=True)
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Sentetik işlem veri seti üretir (eğitim amaçlı).")
    parser.add_argument("--customers", type=int, default=2000)
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--fraud-events", type=int, default=None,
                        help="Dolandırıcılık olayı sayısı (varsayılan: toplam işlemin ~%%1'i olacak şekilde)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("data/transactions.csv"))
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    start = pd.Timestamp("2026-01-01")

    customers = build_customers(rng, args.customers)
    normal = generate_normal(rng, customers, start, args.days)
    # Bir olay ortalama ~2.7 işlem üretir; hedef: işlemlerin ~%1'i dolandırıcılık
    n_events = args.fraud_events or max(1, int(len(normal) * 0.01 / 2.7))
    fraud = generate_fraud(rng, customers, start, args.days, n_events)

    df = pd.DataFrame(normal + fraud)
    df["timestamp"] = df["timestamp"].dt.floor("s")
    df = df.sort_values("timestamp").reset_index(drop=True)
    df.insert(0, "transaction_id", [f"T{i:07d}" for i in range(1, len(df) + 1)])
    df = add_dirty_data(rng, df)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    customers.to_csv(args.out.with_name("customers.csv"), index=False)

    print(f"{len(df):,} işlem yazıldı -> {args.out}")
    print(f"Dolandırıcılık oranı: %{df['is_fraud'].mean() * 100:.2f}")
    print(df["fraud_scenario"].value_counts().to_string())


if __name__ == "__main__":
    main()
