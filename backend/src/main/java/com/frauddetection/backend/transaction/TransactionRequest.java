package com.frauddetection.backend.transaction;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/** Backend'e gönderilen yeni işlem. */
public record TransactionRequest(
        @NotBlank String transactionId,
        @NotBlank String customerId,
        @NotNull LocalDateTime timestamp,
        @NotNull @DecimalMin(value = "0.01") BigDecimal amount,
        String merchantCategory,
        @NotBlank @Pattern(regexp = "PURCHASE|ONLINE_PURCHASE|TRANSFER|WITHDRAWAL") String transactionType,
        @NotBlank String city,
        @NotBlank String deviceId,
        /** SADECE SİMÜLASYON: sentetik verideki gerçek etiket (gerçek sistemde gönderilmez). */
        Boolean actualFraud) {
}
