package com.example.rental.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import jakarta.persistence.Version;

@Entity
@Table(name = "cars")
public class Car {

    @Id
    @Column(length = 16)
    private String plate;
    private String brand;
    private String category;
    private boolean rented;

    @Version
    private long version;

    public Car() {}

    public Car(String plate, String brand) {
        this(plate, brand, "standard");
    }

    public Car(String plate, String brand, String category) {
        this.plate = plate;
        this.brand = brand;
        this.category = category;
        this.rented = false;
    }

    public String getPlate() {
        return plate;
    }

    public void setPlate(String plate) {
        this.plate = plate;
    }

    public String getBrand() {
        return brand;
    }

    public void setBrand(String brand) {
        this.brand = brand;
    }

    public String getCategory() {
        return category;
    }

    public void setCategory(String category) {
        this.category = category;
    }

    public boolean isRented() {
        return rented;
    }

    public void setRented(boolean rented) {
        this.rented = rented;
    }
}
