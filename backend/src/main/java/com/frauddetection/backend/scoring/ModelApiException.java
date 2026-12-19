package com.frauddetection.backend.scoring;

public class ModelApiException extends RuntimeException {
    public ModelApiException(String message, Throwable cause) {
        super(message, cause);
    }
}
