package com.example.rental.pricing;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.springframework.http.HttpMethod.POST;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class PricingClientTest {

    private MockRestServiceServer server;
    private PricingClient client;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder()
                .baseUrl("http://pricing-service:8000");
        server = MockRestServiceServer.bindTo(builder).build();
        client = new PricingClient(builder.build());
    }

    @Test
    void createsQuoteFromRemoteService() {
        server.expect(requestTo("http://pricing-service:8000/quotes"))
                .andExpect(method(POST))
                .andExpect(content().json("""
                        {"category":"economy","days":3}
                        """))
                .andRespond(withSuccess("""
                        {
                          "category": "economy",
                          "days": 3,
                          "daily_rate": 40.0,
                          "total": 120.0,
                          "currency": "EUR"
                        }
                        """, MediaType.APPLICATION_JSON));

        Quote quote = client.createQuote("economy", 3);

        assertEquals(120.0, quote.total());
        assertEquals("EUR", quote.currency());
        server.verify();
    }

    @Test
    void mapsRemoteFailureToServiceUnavailable() {
        server.expect(requestTo("http://pricing-service:8000/quotes"))
                .andExpect(method(POST))
                .andRespond(withStatus(HttpStatus.SERVICE_UNAVAILABLE));

        assertThrows(
                PricingServiceUnavailableException.class,
                () -> client.createQuote("economy", 3));
        server.verify();
    }
}
