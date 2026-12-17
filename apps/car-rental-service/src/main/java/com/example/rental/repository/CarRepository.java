package com.example.rental.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;

import com.example.rental.entity.Car;

public interface CarRepository extends JpaRepository<Car, String> {

    List<Car> findAllByOrderByPlateAsc();
}
