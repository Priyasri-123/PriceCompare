CREATE DATABASE price_comparison_db;
USE price_comparison_db;

-- Table for User Management Module [cite: 63]
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL,
    password VARCHAR(255) NOT NULL
);

-- Table for Wishlist & Price Tracking [cite: 74-76]
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_name VARCHAR(255),
    platform VARCHAR(50),
    current_price DECIMAL(10, 2),
    rating VARCHAR(10),
    link TEXT,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);