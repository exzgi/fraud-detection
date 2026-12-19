package com.frauddetection.backend.transaction;

import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;

/**
 * Müşterinin geçmiş işlemlerinden modelin ihtiyaç duyduğu bağlamı tek bir SQL sorgusuyla hesaplar.
 * Sadece işlem zamanından ÖNCEKİ kayıtlara bakılır (veri sızıntısını önlemek için).
 */
@Component
public class CustomerContextQuery {

    private static final String SQL = """
            SELECT AVG(amount)                                                                AS avg_amount,
                   EXTRACT(EPOCH FROM (CAST(:ts AS timestamp) - MAX(occurred_at)))            AS seconds_since_last,
                   COUNT(*) FILTER (WHERE occurred_at > CAST(:ts AS timestamp) - INTERVAL '1 hour')   AS count_1h,
                   COALESCE(SUM(amount) FILTER (WHERE occurred_at > CAST(:ts AS timestamp) - INTERVAL '24 hours'), 0)
                                                                                              AS sum_24h,
                   COALESCE(BOOL_OR(device_id = :device), FALSE)                              AS device_seen
            FROM transactions
            WHERE customer_id = :customer AND occurred_at < CAST(:ts AS timestamp)
            """;

    private final NamedParameterJdbcTemplate jdbc;

    public CustomerContextQuery(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public CustomerContext forTransaction(String customerId, String deviceId, LocalDateTime occurredAt) {
        var params = new MapSqlParameterSource()
                .addValue("customer", customerId)
                .addValue("device", deviceId)
                .addValue("ts", occurredAt);
        return jdbc.queryForObject(SQL, params, (rs, i) -> new CustomerContext(
                rs.getBigDecimal("avg_amount"),
                !rs.getBoolean("device_seen"),
                rs.getObject("seconds_since_last") == null ? null : rs.getDouble("seconds_since_last"),
                rs.getInt("count_1h"),
                rs.getBigDecimal("sum_24h")));
    }
}
