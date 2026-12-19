package com.frauddetection.backend.scoring;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;

/** Python model API'sinin cevabı. */
public record ModelResponse(
        @JsonProperty("transaction_id") String transactionId,
        @JsonProperty("fraud_score") double fraudScore,
        @JsonProperty("is_suspicious") boolean suspicious,
        @JsonProperty("threshold") double threshold,
        @JsonProperty("model_name") String modelName,
        @JsonProperty("reasons") List<ModelReason> reasons) {

    public record ModelReason(String feature, double effect, String text) {
    }
}
