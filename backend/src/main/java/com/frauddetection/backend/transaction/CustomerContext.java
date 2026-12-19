package com.frauddetection.backend.transaction;

import java.math.BigDecimal;

/**
 * Bir işlemden ÖNCEKİ müşteri geçmişinden hesaplanan davranışsal bilgiler.
 * Python tarafındaki ml/features.py ile aynı tanımlar kullanılır.
 */
public record CustomerContext(
        BigDecimal customerAvgAmount,   // önceki işlemlerin ortalama tutarı (geçmiş yoksa null)
        boolean newDevice,              // bu cihaz müşteri için ilk kez mi görülüyor?
        Double secondsSinceLastTx,      // önceki işlemden bu yana geçen saniye (geçmiş yoksa null)
        int txCountLast1h,              // son 1 saatteki işlem sayısı
        BigDecimal amountSumLast24h) {  // son 24 saatteki toplam tutar
}
