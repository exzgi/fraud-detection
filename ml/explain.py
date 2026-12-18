"""
İşlem bazında açıklama: "Bu işlem neden şüpheli bulundu?"

Yöntem (basit ve her modelle çalışır): Her özelliği tek tek "tipik bir normal
işlemin" değeriyle değiştirip skorun ne kadar düştüğüne bakıyoruz. Skoru en çok
düşüren özellikler, işlemi şüpheli yapan sebeplerdir.

Bu, SHAP gibi kütüphanelerin yaptığının sadeleştirilmiş bir versiyonudur.
Etkileşimleri tam yakalamaz ama okunması ve anlatılması kolaydır.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Sebeplerin kullanıcıya gösterilecek Türkçe karşılıkları
REASON_TEXT = {
    "hour": "İşlem saati ({hour:.0f}:00)",
    "is_night": "Gece saatinde yapılan işlem",
    "day_of_week": "Haftanın günü",
    "is_other_city": "Müşterinin yaşadığı şehir dışında yapılan işlem",
    "is_new_device": "Müşteri için yeni bir cihaz",
    "seconds_since_last_tx": "Önceki işlemden çok kısa süre sonra ({seconds_since_last_tx:.0f} sn)",
    "tx_count_last_1h": "Son 1 saatte {tx_count_last_1h:.0f} işlem daha yapılmış",
    "amount_sum_last_24h_log": "Son 24 saatteki toplam harcama yüksek",
    "account_age_days": "Hesap yaşı ({account_age_days:.0f} gün)",
}


def _amount_text(feat: str, values: dict, reference: dict) -> str:
    """Tutar sebepleri için yön bilgisini (yüksek/düşük) içeren metin üretir."""
    if feat == "amount_to_customer_avg":
        ratio = values[feat]
        if ratio >= 1:
            return f"Tutar, müşterinin ortalama harcamasının {ratio:.1f} katı"
        return f"Tutar, müşterinin ortalama harcamasına göre çok düşük (oran {ratio:.2f})"
    amount = np.expm1(values["amount_log"])
    typical = np.expm1(reference["amount_log"])
    direction = "yüksek" if amount > typical else "düşük"
    return f"İşlem tutarı ({amount:,.0f} TL) tipik bir işleme göre çok {direction}"


def explain(bundle: dict, row: pd.DataFrame, top_n: int = 3, min_effect: float = 0.02) -> list[dict]:
    """Tek satırlık bir DataFrame için en etkili sebepleri döndürür.

    Dönen her öğe: feature, effect (skora katkı), text (okunabilir açıklama).
    """
    model = bundle["model"]
    reference = bundle["normal_reference"]
    base_score = float(model.predict_proba(row)[:, 1][0])

    variants = []
    for feat in bundle["numeric_features"]:
        v = row.copy()
        v[feat] = reference[feat]
        variants.append(v)
    scores = model.predict_proba(pd.concat(variants, ignore_index=True))[:, 1]

    values = row.iloc[0].to_dict()
    reasons = []
    for feat, s in zip(bundle["numeric_features"], scores):
        effect = base_score - float(s)
        if effect >= min_effect:
            try:
                if feat in ("amount_log", "amount_to_customer_avg"):
                    text = _amount_text(feat, values, reference)
                else:
                    text = REASON_TEXT.get(feat, feat).format(**values)
            except (KeyError, ValueError):
                text = REASON_TEXT.get(feat, feat)
            reasons.append({"feature": feat, "effect": round(effect, 3), "text": text})
    reasons.sort(key=lambda r: r["effect"], reverse=True)
    return reasons[:top_n]
