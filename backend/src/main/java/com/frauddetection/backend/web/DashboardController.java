package com.frauddetection.backend.web;

import com.frauddetection.backend.customer.CustomerRepository;
import com.frauddetection.backend.scoring.ModelApiException;
import com.frauddetection.backend.stats.StatsService;
import com.frauddetection.backend.transaction.NotFoundException;
import com.frauddetection.backend.transaction.TransactionRecord;
import com.frauddetection.backend.transaction.TransactionRepository;
import com.frauddetection.backend.transaction.TransactionRequest;
import com.frauddetection.backend.transaction.TransactionService;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;

import java.util.List;
import java.util.UUID;

/** Thymeleaf ile sunulan basit dashboard sayfaları. */
@Controller
public class DashboardController {

    static final List<String> CITIES = List.of("Istanbul", "Ankara", "Izmir", "Bursa", "Antalya", "Adana",
            "Konya", "Gaziantep", "Kayseri", "Eskisehir", "Trabzon", "Samsun");
    static final List<String> CATEGORIES = List.of("grocery", "restaurant", "transport", "clothing", "electronics",
            "online_retail", "utilities", "entertainment", "travel", "jewelry");
    static final List<String> TYPES = List.of("PURCHASE", "ONLINE_PURCHASE", "TRANSFER", "WITHDRAWAL");

    private final StatsService stats;
    private final TransactionRepository transactions;
    private final TransactionService service;
    private final CustomerRepository customers;

    public DashboardController(StatsService stats, TransactionRepository transactions,
                               TransactionService service, CustomerRepository customers) {
        this.stats = stats;
        this.transactions = transactions;
        this.service = service;
        this.customers = customers;
    }

    @ModelAttribute("labels")
    public FeatureLabelsView labels() {
        return new FeatureLabelsView();
    }

    @org.springframework.web.bind.annotation.ExceptionHandler(NotFoundException.class)
    @org.springframework.web.bind.annotation.ResponseStatus(org.springframework.http.HttpStatus.NOT_FOUND)
    public String notFound(NotFoundException e, Model model) {
        model.addAttribute("message", e.getMessage());
        return "not-found";
    }

    @GetMapping("/")
    public String dashboard(@RequestParam(defaultValue = "suspicious") String filter,
                            @RequestParam(defaultValue = "0") int page, Model model) {
        var pageable = PageRequest.of(Math.max(page, 0), 25, Sort.by(Sort.Direction.DESC, "occurredAt"));
        var source = TransactionRecord.Source.LIVE;
        var result = "all".equals(filter)
                ? transactions.findBySource(source, pageable)
                : transactions.findBySourceAndSuspiciousTrue(source, pageable);
        model.addAttribute("stats", stats.current());
        model.addAttribute("page", result);
        model.addAttribute("filter", "all".equals(filter) ? "all" : "suspicious");
        return "dashboard";
    }

    @GetMapping("/transactions/{transactionId}")
    public String detail(@PathVariable String transactionId, Model model) {
        var tx = transactions.findByTransactionId(transactionId)
                .orElseThrow(() -> new NotFoundException("İşlem bulunamadı: " + transactionId));
        model.addAttribute("tx", tx);
        model.addAttribute("customer", customers.findById(tx.getCustomerId()).orElse(null));
        return "detail";
    }

    @GetMapping("/test")
    public String testForm(Model model) {
        addFormOptions(model, new ManualTransactionForm(), null);
        return "test";
    }

    @PostMapping("/test")
    public String submitTest(@ModelAttribute("form") ManualTransactionForm form, Model model) {
        try {
            if (!customers.existsById(form.getCustomerId())) {
                throw new NotFoundException("Müşteri bulunamadı: " + form.getCustomerId()
                        + ". Önce simülatörü çalıştırdığından emin ol (C00001 - C02000).");
            }
            if (form.getAmount() == null || form.getAmount().signum() <= 0 || form.getTimestamp() == null) {
                throw new IllegalArgumentException("Tutar sıfırdan büyük olmalı ve tarih dolu olmalı.");
            }
            String device = form.isNewDevice()
                    ? "NEW-" + UUID.randomUUID().toString().substring(0, 8)
                    : transactions.findFirstByCustomerIdOrderByOccurredAtDesc(form.getCustomerId())
                    .map(TransactionRecord::getDeviceId).orElse("UNKNOWN");
            var saved = service.scoreAndSave(new TransactionRequest(
                    "MANUAL-" + UUID.randomUUID().toString().substring(0, 8), form.getCustomerId(),
                    form.getTimestamp(), form.getAmount(), form.getMerchantCategory(), form.getTransactionType(),
                    form.getCity(), device, null));
            return "redirect:/transactions/" + saved.getTransactionId();
        } catch (NotFoundException | IllegalArgumentException | ModelApiException e) {
            addFormOptions(model, form, e.getMessage());
            return "test";
        }
    }

    private void addFormOptions(Model model, ManualTransactionForm form, String error) {
        model.addAttribute("form", form);
        model.addAttribute("cities", CITIES);
        model.addAttribute("categories", CATEGORIES);
        model.addAttribute("types", TYPES);
        model.addAttribute("error", error);
    }

    /** Şablonlarda ${labels.of('feature')} şeklinde kullanılır. */
    public static class FeatureLabelsView {
        public String of(String feature) {
            return FeatureLabels.of(feature);
        }
    }
}
