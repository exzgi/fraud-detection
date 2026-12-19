package com.frauddetection.backend.transaction;

import jakarta.persistence.CollectionTable;
import jakarta.persistence.Column;
import jakarta.persistence.ElementCollection;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.OrderColumn;
import jakarta.persistence.Table;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/** Veritabanındaki bir işlem ve (varsa) model sonucu. */
@Entity
@Table(name = "transactions")
public class TransactionRecord {

    public enum Source { IMPORT, LIVE }

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "transaction_id", nullable = false, unique = true)
    private String transactionId;

    @Column(name = "customer_id", nullable = false)
    private String customerId;

    @Column(name = "occurred_at", nullable = false)
    private LocalDateTime occurredAt;

    @Column(nullable = false)
    private BigDecimal amount;

    @Column(name = "merchant_category")
    private String merchantCategory;

    @Column(name = "transaction_type", nullable = false)
    private String transactionType;

    @Column(nullable = false)
    private String city;

    @Column(name = "device_id", nullable = false)
    private String deviceId;

    @Column(nullable = false)
    @jakarta.persistence.Enumerated(jakarta.persistence.EnumType.STRING)
    private Source source;

    @Column(name = "customer_avg_amount")
    private BigDecimal customerAvgAmount;

    @Column(name = "is_new_device")
    private Boolean newDevice;

    @Column(name = "seconds_since_last_tx")
    private Double secondsSinceLastTx;

    @Column(name = "tx_count_last_1h")
    private Integer txCountLast1h;

    @Column(name = "amount_sum_last_24h")
    private BigDecimal amountSumLast24h;

    @Column(name = "fraud_score")
    private Double fraudScore;

    private Boolean suspicious;

    private Double threshold;

    @Column(name = "model_name")
    private String modelName;

    @Column(name = "scored_at")
    private LocalDateTime scoredAt;

    /** SADECE SİMÜLASYON: sentetik verideki gerçek etiket. */
    @Column(name = "actual_fraud")
    private Boolean actualFraud;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(name = "transaction_reasons", joinColumns = @JoinColumn(name = "transaction_pk"))
    @OrderColumn(name = "position")
    private List<Reason> reasons = new ArrayList<>();

    protected TransactionRecord() {
    }

    public TransactionRecord(String transactionId, String customerId, LocalDateTime occurredAt, BigDecimal amount,
                             String merchantCategory, String transactionType, String city, String deviceId,
                             Source source, Boolean actualFraud) {
        this.transactionId = transactionId;
        this.customerId = customerId;
        this.occurredAt = occurredAt;
        this.amount = amount;
        this.merchantCategory = merchantCategory;
        this.transactionType = transactionType;
        this.city = city;
        this.deviceId = deviceId;
        this.source = source;
        this.actualFraud = actualFraud;
    }

    public void applyContext(CustomerContext ctx) {
        this.customerAvgAmount = ctx.customerAvgAmount();
        this.newDevice = ctx.newDevice();
        this.secondsSinceLastTx = ctx.secondsSinceLastTx();
        this.txCountLast1h = ctx.txCountLast1h();
        this.amountSumLast24h = ctx.amountSumLast24h();
    }

    public void applyScore(double score, boolean suspicious, double threshold, String modelName,
                           List<Reason> reasons, LocalDateTime scoredAt) {
        this.fraudScore = score;
        this.suspicious = suspicious;
        this.threshold = threshold;
        this.modelName = modelName;
        this.reasons = new ArrayList<>(reasons);
        this.scoredAt = scoredAt;
    }

    public Long getId() { return id; }
    public String getTransactionId() { return transactionId; }
    public String getCustomerId() { return customerId; }
    public LocalDateTime getOccurredAt() { return occurredAt; }
    public BigDecimal getAmount() { return amount; }
    public String getMerchantCategory() { return merchantCategory; }
    public String getTransactionType() { return transactionType; }
    public String getCity() { return city; }
    public String getDeviceId() { return deviceId; }
    public Source getSource() { return source; }
    public BigDecimal getCustomerAvgAmount() { return customerAvgAmount; }
    public Boolean getNewDevice() { return newDevice; }
    public Double getSecondsSinceLastTx() { return secondsSinceLastTx; }
    public Integer getTxCountLast1h() { return txCountLast1h; }
    public BigDecimal getAmountSumLast24h() { return amountSumLast24h; }
    public Double getFraudScore() { return fraudScore; }
    public Boolean getSuspicious() { return suspicious; }
    public Double getThreshold() { return threshold; }
    public String getModelName() { return modelName; }
    public LocalDateTime getScoredAt() { return scoredAt; }
    public Boolean getActualFraud() { return actualFraud; }
    public List<Reason> getReasons() { return reasons; }
}
