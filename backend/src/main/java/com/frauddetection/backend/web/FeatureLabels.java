package com.frauddetection.backend.web;

import java.util.Map;

/** Model özelliklerinin dashboard'da gösterilecek Türkçe adları. */
public final class FeatureLabels {

    private static final Map<String, String> LABELS = Map.ofEntries(
            Map.entry("amount_to_customer_avg", "Müşteri ortalamasına göre tutar"),
            Map.entry("amount_log", "İşlem tutarı"),
            Map.entry("is_other_city", "Farklı şehir"),
            Map.entry("is_new_device", "Yeni cihaz"),
            Map.entry("is_night", "Gece saati"),
            Map.entry("hour", "İşlem saati"),
            Map.entry("day_of_week", "Haftanın günü"),
            Map.entry("seconds_since_last_tx", "Önceki işleme yakınlık"),
            Map.entry("tx_count_last_1h", "Son 1 saatteki işlem sayısı"),
            Map.entry("amount_sum_last_24h_log", "Son 24 saatteki harcama"),
            Map.entry("account_age_days", "Hesap yaşı"));

    private FeatureLabels() {
    }

    public static String of(String feature) {
        return LABELS.getOrDefault(feature, feature);
    }
}
