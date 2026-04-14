-- Doctor Appointment & Hospital Management System
-- Database Schema
-- Run this script first: mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS doctor_db;
USE doctor_db;

-- Drop tables in reverse dependency order (for re-runs)
DROP TABLE IF EXISTS appointments;
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS doctors;
DROP TABLE IF EXISTS admins;

-- -------------------------------------------------------
-- Table: patients
-- -------------------------------------------------------
CREATE TABLE patients (
    id       INT PRIMARY KEY AUTO_INCREMENT,
    name     VARCHAR(100) NOT NULL,
    email    VARCHAR(100) UNIQUE NOT NULL,
    phone    VARCHAR(10)  NOT NULL,
    password VARCHAR(255) NOT NULL   -- bcrypt hash, never plain text
);

-- -------------------------------------------------------
-- Table: doctors
-- -------------------------------------------------------
CREATE TABLE doctors (
    id             INT PRIMARY KEY AUTO_INCREMENT,
    name           VARCHAR(100) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    experience     INT          NOT NULL,
    availability   ENUM('Available', 'On Leave') DEFAULT 'Available',
    email          VARCHAR(100) UNIQUE,
    password       VARCHAR(255)   -- bcrypt hash; NULL until account is set up
);

-- -------------------------------------------------------
-- Table: appointments
-- -------------------------------------------------------
CREATE TABLE appointments (
    id               INT PRIMARY KEY AUTO_INCREMENT,
    patient_id       INT  NOT NULL,
    doctor_id        INT  NOT NULL,
    appointment_date DATE NOT NULL,
    time_slot        ENUM('Morning', 'Afternoon', 'Evening') NOT NULL,
    status           ENUM('Pending', 'Approved', 'Rejected') DEFAULT 'Pending',
    FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id)  REFERENCES doctors(id)  ON DELETE CASCADE,
    -- Prevents two patients booking the same doctor at the same time slot on the same day
    UNIQUE KEY no_double_book (doctor_id, appointment_date, time_slot)
);

-- -------------------------------------------------------
-- Table: admins
-- -------------------------------------------------------
CREATE TABLE admins (
    id       INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50)  UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL   -- bcrypt hash
);

-- -------------------------------------------------------
-- Seed: Sample Doctors
-- -------------------------------------------------------
INSERT INTO doctors (name, specialization, experience, availability) VALUES
    ('Dr. Ananya Sharma',  'Cardiologist',       12, 'Available'),
    ('Dr. Rajesh Mehta',   'Neurologist',         8, 'Available'),
    ('Dr. Priya Nair',     'Dermatologist',       5, 'Available'),
    ('Dr. Suresh Kumar',   'Orthopedic Surgeon', 15, 'Available'),
    ('Dr. Meena Iyer',     'Gynecologist',       10, 'On Leave'),
    ('Dr. Arjun Patel',    'General Physician',   3, 'Available');

-- NOTE: Admin account is seeded separately via seed.py
--       (bcrypt hash must be generated at runtime)
