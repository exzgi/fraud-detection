package com.frauddetection.backend.web;

import org.springframework.format.annotation.DateTimeFormat;

import java.math.BigDecimal;
import java.time.LocalDateTime;

/** Dashboard'daki "İşlem test et" formu. */
public class ManualTransactionForm {

    private String customerId = "C00042";
    private BigDecimal amount = new BigDecimal("4850");
    private String merchantCategory = "electronics";
    private String transactionType = "ONLINE_PURCHASE";
    private String city = "Izmir";
    private boolean newDevice = true;
    @DateTimeFormat(iso = DateTimeFormat.ISO.DATE_TIME)
    private LocalDateTime timestamp = LocalDateTime.of(2026, 4, 1, 2, 41);

    public String getCustomerId() { return customerId; }
    public void setCustomerId(String customerId) { this.customerId = customerId; }
    public BigDecimal getAmount() { return amount; }
    public void setAmount(BigDecimal amount) { this.amount = amount; }
    public String getMerchantCategory() { return merchantCategory; }
    public void setMerchantCategory(String merchantCategory) { this.merchantCategory = merchantCategory; }
    public String getTransactionType() { return transactionType; }
    public void setTransactionType(String transactionType) { this.transactionType = transactionType; }
    public String getCity() { return city; }
    public void setCity(String city) { this.city = city; }
    public boolean isNewDevice() { return newDevice; }
    public void setNewDevice(boolean newDevice) { this.newDevice = newDevice; }
    public LocalDateTime getTimestamp() { return timestamp; }
    public void setTimestamp(LocalDateTime timestamp) { this.timestamp = timestamp; }
}
