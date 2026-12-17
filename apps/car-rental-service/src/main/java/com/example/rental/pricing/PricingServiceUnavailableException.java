package com.example.rental.pricing;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

@ResponseStatus(HttpStatus.SERVICE_UNAVAILABLE)
public class PricingServiceUnavailableException extends RuntimeException {

    public PricingServiceUnavailableException(String message, Throwable cause) {
        super(message, cause);
    }
}
