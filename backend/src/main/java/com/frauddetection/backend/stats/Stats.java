package com.frauddetection.backend.stats;

import java.util.List;

/**
 * Canlı skorlanan işlemlerin özeti.
 * "Simülasyon" alanları, sentetik verideki gerçek etiketlerle hesaplanır; gerçek sistemde
 * bu bilgi ancak haftalar sonra (müşteri itirazlarıyla) öğrenilebilir.
 */
public record Stats(
        long scoredTransactions,
        long suspiciousTransactions,
        double suspiciousRate,
        long importedHistory,
        Simulation simulation,
        List<ReasonCount> topReasons) {

    public record Simulation(long truePositives, long falsePositives, long falseNegatives, long trueNegatives,
                             double precision, double recall, double falsePositiveRate) {
    }

    public record ReasonCount(String feature, String example, long count) {
    }
}
