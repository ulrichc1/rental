package com.example.rental;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;

import com.example.rental.support.PostgresContainerConfig;

@SpringBootTest
@Import(PostgresContainerConfig.class)
class RentalApplicationTests {

	@Test
	void contextLoads() {
	}

}
