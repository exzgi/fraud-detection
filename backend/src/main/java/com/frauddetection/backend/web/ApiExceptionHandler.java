package com.frauddetection.backend.web;

import com.frauddetection.backend.scoring.ModelApiException;
import com.frauddetection.backend.transaction.DuplicateTransactionException;
import com.frauddetection.backend.transaction.NotFoundException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.bind.annotation.RestControllerAdvice;

/** Hataları anlaşılır JSON cevaplarına çevirir (RFC 9457 Problem Details). */
@RestControllerAdvice(annotations = RestController.class)
public class ApiExceptionHandler {

    @ExceptionHandler(NotFoundException.class)
    public ProblemDetail notFound(NotFoundException e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, e.getMessage());
    }

    @ExceptionHandler(DuplicateTransactionException.class)
    public ProblemDetail duplicate(DuplicateTransactionException e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.CONFLICT, e.getMessage());
    }

    @ExceptionHandler(ModelApiException.class)
    public ProblemDetail modelApiDown(ModelApiException e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.SERVICE_UNAVAILABLE, e.getMessage());
    }
}
