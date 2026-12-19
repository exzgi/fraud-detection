package com.frauddetection.backend.stats;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

@Service
public class StatsService {

    private final JdbcTemplate jdbc;

    public StatsService(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Stats current() {
        var counts = jdbc.queryForMap("""
                SELECT COUNT(*) FILTER (WHERE source = 'LIVE')                                        AS scored,
                       COUNT(*) FILTER (WHERE source = 'LIVE' AND suspicious)                         AS suspicious,
                       COUNT(*) FILTER (WHERE source = 'IMPORT')                                      AS imported,
                       COUNT(*) FILTER (WHERE source = 'LIVE' AND suspicious AND actual_fraud)         AS tp,
                       COUNT(*) FILTER (WHERE source = 'LIVE' AND suspicious AND NOT actual_fraud)     AS fp,
                       COUNT(*) FILTER (WHERE source = 'LIVE' AND NOT suspicious AND actual_fraud)     AS fn,
                       COUNT(*) FILTER (WHERE source = 'LIVE' AND NOT suspicious AND NOT actual_fraud) AS tn
                FROM transactions
                """);
        long scored = num(counts.get("scored"));
        long suspicious = num(counts.get("suspicious"));
        long tp = num(counts.get("tp")), fp = num(counts.get("fp")), fn = num(counts.get("fn")), tn = num(counts.get("tn"));

        var topReasons = jdbc.query("""
                SELECT r.feature, MIN(r.text) AS example, COUNT(*) AS cnt
                FROM transaction_reasons r
                WHERE r.position = 0
                GROUP BY r.feature
                ORDER BY cnt DESC
                LIMIT 5
                """, (rs, i) -> new Stats.ReasonCount(rs.getString("feature"), rs.getString("example"), rs.getLong("cnt")));

        return new Stats(
                scored, suspicious, ratio(suspicious, scored), num(counts.get("imported")),
                new Stats.Simulation(tp, fp, fn, tn, ratio(tp, tp + fp), ratio(tp, tp + fn), ratio(fp, fp + tn)),
                topReasons);
    }

    private static long num(Object o) {
        return o == null ? 0 : ((Number) o).longValue();
    }

    private static double ratio(long a, long b) {
        return b == 0 ? 0.0 : (double) a / b;
    }
}
