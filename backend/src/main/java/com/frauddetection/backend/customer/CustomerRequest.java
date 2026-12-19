package com.frauddetection.backend.customer;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.time.LocalDate;

public record CustomerRequest(
        @NotBlank String customerId,
        @NotBlank String homeCity,
        @NotNull LocalDate accountOpenedOn) {
}
