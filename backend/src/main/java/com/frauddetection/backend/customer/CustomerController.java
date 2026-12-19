package com.frauddetection.backend.customer;

import jakarta.validation.Valid;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/customers")
public class CustomerController {

    private final CustomerRepository customers;

    public CustomerController(CustomerRepository customers) {
        this.customers = customers;
    }

    /** Müşterileri toplu olarak ekler veya günceller (simülatör kullanır). */
    @PostMapping
    @Transactional
    public Map<String, Integer> upsert(@RequestBody List<@Valid CustomerRequest> requests) {
        for (CustomerRequest r : requests) {
            customers.findById(r.customerId()).ifPresentOrElse(
                    c -> c.update(r.homeCity(), r.accountOpenedOn()),
                    () -> customers.save(new Customer(r.customerId(), r.homeCity(), r.accountOpenedOn())));
        }
        return Map.of("saved", requests.size());
    }
}
