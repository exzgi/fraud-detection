package com.frauddetection.backend.transaction;

import com.frauddetection.backend.customer.Customer;
import com.frauddetection.backend.customer.CustomerRepository;
import com.frauddetection.backend.scoring.ModelApiClient;
import com.frauddetection.backend.scoring.ModelRequest;
import com.frauddetection.backend.scoring.ModelResponse;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.temporal.ChronoUnit;
import java.util.List;

@Service
public class TransactionService {

    private final TransactionRepository transactions;
    private final CustomerRepository customers;
    private final CustomerContextQuery contextQuery;
    private final ModelApiClient modelApi;
    private final JdbcTemplate jdbc;

    public TransactionService(TransactionRepository transactions, CustomerRepository customers,
                              CustomerContextQuery contextQuery, ModelApiClient modelApi, JdbcTemplate jdbc) {
        this.transactions = transactions;
        this.customers = customers;
        this.contextQuery = contextQuery;
        this.modelApi = modelApi;
        this.jdbc = jdbc;
    }

    /**
     * Yeni bir işlemi skorlar ve kaydeder:
     * 1) Müşteri profilini bulur, 2) geçmişten bağlamı hesaplar,
     * 3) model API'sine sorar, 4) işlemi, skoru ve sebepleri kaydeder.
     */
    @Transactional
    public TransactionRecord scoreAndSave(TransactionRequest req) {
        if (transactions.existsByTransactionId(req.transactionId())) {
            throw new DuplicateTransactionException("Bu transactionId zaten kayıtlı: " + req.transactionId());
        }
        Customer customer = customers.findById(req.customerId())
                .orElseThrow(() -> new NotFoundException("Müşteri bulunamadı: " + req.customerId()));

        CustomerContext ctx = contextQuery.forTransaction(req.customerId(), req.deviceId(), req.timestamp());
        long accountAgeDays = Math.max(0, ChronoUnit.DAYS.between(customer.getAccountOpenedOn(), req.timestamp().toLocalDate()));

        ModelResponse result = modelApi.predict(new ModelRequest(
                req.transactionId(), req.customerId(), req.timestamp(), req.amount(),
                req.merchantCategory(), req.transactionType(), req.city(), customer.getHomeCity(),
                accountAgeDays, ctx.customerAvgAmount(), ctx.newDevice(), ctx.secondsSinceLastTx(),
                ctx.txCountLast1h(), ctx.amountSumLast24h()));

        var record = new TransactionRecord(req.transactionId(), req.customerId(), req.timestamp(), req.amount(),
                req.merchantCategory(), req.transactionType(), req.city(), req.deviceId(),
                TransactionRecord.Source.LIVE, req.actualFraud());
        record.applyContext(ctx);
        List<Reason> reasons = result.reasons() == null ? List.of() : result.reasons().stream()
                .map(r -> new Reason(r.feature(), r.effect(), r.text())).toList();
        record.applyScore(result.fraudScore(), result.suspicious(), result.threshold(), result.modelName(),
                reasons, LocalDateTime.now());
        return transactions.save(record);
    }

    /**
     * Geçmiş işlemleri SKORLAMADAN toplu olarak ekler. Müşterilerin davranış geçmişini oluşturmak
     * için kullanılır (ör. "bu müşterinin ortalama harcaması"). Var olan transactionId'ler atlanır.
     */
    @Transactional
    public int importHistory(List<TransactionRequest> requests) {
        String sql = """
                INSERT INTO transactions (transaction_id, customer_id, occurred_at, amount, merchant_category,
                                          transaction_type, city, device_id, source, actual_fraud)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'IMPORT', ?)
                ON CONFLICT (transaction_id) DO NOTHING
                """;
        int[][] counts = jdbc.batchUpdate(sql, requests, 1000, (ps, r) -> {
            ps.setString(1, r.transactionId());
            ps.setString(2, r.customerId());
            ps.setTimestamp(3, Timestamp.valueOf(r.timestamp()));
            ps.setBigDecimal(4, r.amount());
            ps.setString(5, r.merchantCategory());
            ps.setString(6, r.transactionType());
            ps.setString(7, r.city());
            ps.setString(8, r.deviceId());
            ps.setObject(9, r.actualFraud());
        });
        int inserted = 0;
        for (int[] batch : counts) {
            for (int c : batch) {
                inserted += Math.max(c, 0);
            }
        }
        return inserted;
    }
}
