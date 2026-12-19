package com.frauddetection.backend.scoring;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "model-api")
public record ModelApiProperties(String baseUrl, int timeoutSeconds) {
}
