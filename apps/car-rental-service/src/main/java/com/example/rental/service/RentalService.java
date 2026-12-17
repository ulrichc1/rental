package com.example.rental.service;

import java.util.List;
import java.util.Optional;

import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.example.rental.entity.Car;
import com.example.rental.repository.CarRepository;

@Service
public class RentalService {

    private final CarRepository carRepository;

    public RentalService(CarRepository carRepository) {
        this.carRepository = carRepository;
    }

    @Transactional(readOnly = true)
    public List<Car> getAllCars() {
        return carRepository.findAllByOrderByPlateAsc();
    }

    @Transactional(readOnly = true)
    public Optional<Car> getCarByPlate(String plate) {
        return carRepository.findById(plate);
    }

    @Transactional
    public void addCar(Car car) {
        carRepository.save(car);
    }

    public boolean rentCar(String plate) {
        return changeRentedState(plate, false, true);
    }

    public boolean returnCar(String plate) {
        return changeRentedState(plate, true, false);
    }

    /**
     * Moves a car from one rented state to the other. The read and the write are separate
     * transactions on purpose: a concurrent update of the same car is caught by the version
     * column when saving and reported as a refused change.
     */
    private boolean changeRentedState(String plate, boolean expected, boolean target) {
        Optional<Car> car = carRepository.findById(plate);
        if (car.isEmpty() || car.get().isRented() != expected) {
            return false;
        }
        car.get().setRented(target);
        try {
            carRepository.save(car.get());
        } catch (OptimisticLockingFailureException conflict) {
            return false;
        }
        return true;
    }
}
