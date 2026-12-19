package com.frauddetection.backend.customer;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.LocalDate;

@Entity
@Table(name = "customers")
public class Customer {

    @Id
    @Column(name = "customer_id")
    private String customerId;

    @Column(name = "home_city", nullable = false)
    private String homeCity;

    @Column(name = "account_opened_on", nullable = false)
    private LocalDate accountOpenedOn;

    protected Customer() {
    }

    public Customer(String customerId, String homeCity, LocalDate accountOpenedOn) {
        this.customerId = customerId;
        this.homeCity = homeCity;
        this.accountOpenedOn = accountOpenedOn;
    }

    public String getCustomerId() { return customerId; }
    public String getHomeCity() { return homeCity; }
    public LocalDate getAccountOpenedOn() { return accountOpenedOn; }

    public void update(String homeCity, LocalDate accountOpenedOn) {
        this.homeCity = homeCity;
        this.accountOpenedOn = accountOpenedOn;
    }
}
