package com.example.rental.repository;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.jdbc.AutoConfigureTestDatabase;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.context.annotation.Import;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.jdbc.core.JdbcTemplate;

import com.example.rental.entity.Car;
import com.example.rental.support.PostgresContainerConfig;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Import(PostgresContainerConfig.class)
@DisplayName("CarRepository against a real PostgreSQL")
class CarRepositoryTest {

    @Autowired
    private CarRepository repository;

    @Autowired
    private JdbcTemplate jdbc;

    @Test
    @DisplayName("migrations create the schema and seed the three sample cars")
    void migrationsSeedTheSampleCars() {
        List<Car> cars = repository.findAllByOrderByPlateAsc();

        assertEquals(List.of("ABC123", "DEF456", "XYZ789"), cars.stream().map(Car::getPlate).toList());
        assertEquals("premium", repository.findById("DEF456").orElseThrow().getCategory());
    }

    @Test
    @DisplayName("Flyway records the applied migrations")
    void flywayHistoryIsRecorded() {
        Integer applied = jdbc.queryForObject("SELECT count(*) FROM flyway_schema_history WHERE success", Integer.class);

        assertTrue(applied != null && applied >= 2);
    }

    @Test
    @DisplayName("the database refuses a category the pricing service does not know")
    void databaseRejectsUnknownCategory() {
        assertThrows(DataIntegrityViolationException.class,
                () -> repository.saveAndFlush(new Car("BAD001", "Fiat", "utility")));
    }

    @Test
    @DisplayName("a stale write is rejected by the version column")
    void staleWriteIsRejected() {
        Car first = repository.findById("ABC123").orElseThrow();
        jdbc.update("UPDATE cars SET version = version + 1 WHERE plate = 'ABC123'");

        first.setRented(true);

        assertThrows(OptimisticLockingFailureException.class, () -> repository.saveAndFlush(first));
    }
}
