package com.example.rental.pricing;

import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

@Component
public class PricingClient {

    private final RestClient restClient;

    public PricingClient(RestClient pricingRestClient) {
        this.restClient = pricingRestClient;
    }

    public Quote createQuote(String category, int days) {
        try {
            Quote quote = restClient.post()
                    .uri("/quotes")
                    .body(new QuoteRequest(category, days))
                    .retrieve()
                    .body(Quote.class);
            if (quote == null) {
                throw new PricingServiceUnavailableException(
                        "Pricing service returned an empty response", null);
            }
            return quote;
        } catch (RestClientException error) {
            throw new PricingServiceUnavailableException(
                    "Pricing service is unavailable", error);
        }
    }
}
