package com.frauddetection.backend.transaction;

import jakarta.validation.Valid;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/transactions")
public class TransactionController {

    private final TransactionService service;
    private final TransactionRepository repository;

    public TransactionController(TransactionService service, TransactionRepository repository) {
        this.service = service;
        this.repository = repository;
    }

    /** Yeni bir işlemi skorlar, kaydeder ve sonucu döndürür. */
    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public TransactionResponse create(@Valid @RequestBody TransactionRequest request) {
        return TransactionResponse.from(service.scoreAndSave(request));
    }

    /** Geçmiş işlemleri skorlamadan toplu ekler (müşteri geçmişi oluşturmak için). */
    @PostMapping("/import")
    public Map<String, Integer> importHistory(@RequestBody List<@Valid TransactionRequest> requests) {
        return Map.of("received", requests.size(), "inserted", service.importHistory(requests));
    }

    /** Canlı skorlanan işlemleri listeler. suspiciousOnly=true ile sadece şüphelileri döndürür. */
    @GetMapping
    public Page<TransactionResponse> list(@RequestParam(defaultValue = "false") boolean suspiciousOnly,
                                          @RequestParam(defaultValue = "0") int page,
                                          @RequestParam(defaultValue = "20") int size) {
        var pageable = PageRequest.of(page, Math.min(size, 200), Sort.by(Sort.Direction.DESC, "occurredAt"));
        var source = TransactionRecord.Source.LIVE;
        Page<TransactionRecord> result = suspiciousOnly
                ? repository.findBySourceAndSuspiciousTrue(source, pageable)
                : repository.findBySource(source, pageable);
        return result.map(TransactionResponse::from);
    }

    @GetMapping("/{transactionId}")
    public TransactionResponse get(@PathVariable String transactionId) {
        return repository.findByTransactionId(transactionId)
                .map(TransactionResponse::from)
                .orElseThrow(() -> new NotFoundException("İşlem bulunamadı: " + transactionId));
    }
}
