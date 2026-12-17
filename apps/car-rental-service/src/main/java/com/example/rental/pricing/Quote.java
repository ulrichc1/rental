package com.example.rental.pricing;

import com.fasterxml.jackson.annotation.JsonProperty;

public record Quote(
        String category,
        int days,
        @JsonProperty("daily_rate") double dailyRate,
        double total,
        String currency) {
}
