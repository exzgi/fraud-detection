package com.frauddetection.backend.transaction;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

/** API'nin döndürdüğü işlem görünümü. */
public record TransactionResponse(
        String transactionId,
        String customerId,
        LocalDateTime timestamp,
        BigDecimal amount,
        String merchantCategory,
        String transactionType,
        String city,
        String deviceId,
        Double fraudScore,
        Boolean suspicious,
        Double threshold,
        String modelName,
        LocalDateTime scoredAt,
        List<ReasonView> reasons,
        Context context,
        Boolean actualFraud) {

    public record ReasonView(String feature, double effect, String text) {
    }

    public record Context(BigDecimal customerAvgAmount, Boolean newDevice, Double secondsSinceLastTx,
                          Integer txCountLast1h, BigDecimal amountSumLast24h) {
    }

    public static TransactionResponse from(TransactionRecord t) {
        return new TransactionResponse(
                t.getTransactionId(), t.getCustomerId(), t.getOccurredAt(), t.getAmount(),
                t.getMerchantCategory(), t.getTransactionType(), t.getCity(), t.getDeviceId(),
                t.getFraudScore(), t.getSuspicious(), t.getThreshold(), t.getModelName(), t.getScoredAt(),
                t.getReasons().stream().map(r -> new ReasonView(r.getFeature(), r.getEffect(), r.getText())).toList(),
                new Context(t.getCustomerAvgAmount(), t.getNewDevice(), t.getSecondsSinceLastTx(),
                        t.getTxCountLast1h(), t.getAmountSumLast24h()),
                t.getActualFraud());
    }
}
