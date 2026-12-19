package com.frauddetection.backend.transaction;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface TransactionRepository extends JpaRepository<TransactionRecord, Long> {

    Optional<TransactionRecord> findByTransactionId(String transactionId);

    boolean existsByTransactionId(String transactionId);

    Page<TransactionRecord> findBySource(TransactionRecord.Source source, Pageable pageable);

    Optional<TransactionRecord> findFirstByCustomerIdOrderByOccurredAtDesc(String customerId);

    Page<TransactionRecord> findBySourceAndSuspiciousTrue(TransactionRecord.Source source, Pageable pageable);
}
