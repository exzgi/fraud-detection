package com.frauddetection.backend.scoring;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/** Python model API'sinin /predict uç noktasının beklediği gövde. */
public record ModelRequest(
        @JsonProperty("transaction_id") String transactionId,
        @JsonProperty("customer_id") String customerId,
        @JsonProperty("timestamp") LocalDateTime timestamp,
        @JsonProperty("amount") BigDecimal amount,
        @JsonProperty("merchant_category") String merchantCategory,
        @JsonProperty("transaction_type") String transactionType,
        @JsonProperty("city") String city,
        @JsonProperty("home_city") String homeCity,
        @JsonProperty("account_age_days") long accountAgeDays,
        @JsonProperty("customer_avg_amount") BigDecimal customerAvgAmount,
        @JsonProperty("is_new_device") boolean newDevice,
        @JsonProperty("seconds_since_last_tx") Double secondsSinceLastTx,
        @JsonProperty("tx_count_last_1h") int txCountLast1h,
        @JsonProperty("amount_sum_last_24h") BigDecimal amountSumLast24h) {
}
