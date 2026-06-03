-- =============================================================
--  SwiftCart — Database Schema (DDL)
--  Tables: Users, Products, Carts, Cart_Items, Orders
-- =============================================================

CREATE DATABASE IF NOT EXISTS swiftcart
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE swiftcart;

-- ----------------------------
--  1. Users
-- ----------------------------
CREATE TABLE IF NOT EXISTS Users (
    user_id      INT            NOT NULL AUTO_INCREMENT,
    username     VARCHAR(50)    NOT NULL UNIQUE,
    email        VARCHAR(100)   NOT NULL UNIQUE,
    password_hash VARCHAR(255)  NOT NULL,
    full_name    VARCHAR(100),
    created_at   DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (user_id)
);

-- ----------------------------
--  2. Products
-- ----------------------------
CREATE TABLE IF NOT EXISTS Products (
    product_id   INT            NOT NULL AUTO_INCREMENT,
    name         VARCHAR(150)   NOT NULL,
    description  TEXT,
    price        DECIMAL(10,2)  NOT NULL CHECK (price >= 0),
    stock_qty    INT            NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    category     VARCHAR(80),
    created_at   DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (product_id),
    INDEX idx_products_category (category)
);

-- ----------------------------
--  3. Carts
--     One active cart per user (status distinguishes active vs. checked-out)
-- ----------------------------
CREATE TABLE IF NOT EXISTS Carts (
    cart_id      INT            NOT NULL AUTO_INCREMENT,
    user_id      INT            NOT NULL,
    status       ENUM('active', 'checked_out', 'abandoned')
                               NOT NULL DEFAULT 'active',
    created_at   DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP
                               ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (cart_id),
    FOREIGN KEY (user_id) REFERENCES Users(user_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    INDEX idx_carts_user (user_id)
);

-- ----------------------------
--  4. Cart_Items
--     Line items inside a cart; quantity validated >= 1
-- ----------------------------
CREATE TABLE IF NOT EXISTS Cart_Items (
    cart_item_id INT            NOT NULL AUTO_INCREMENT,
    cart_id      INT            NOT NULL,
    product_id   INT            NOT NULL,
    quantity     INT            NOT NULL DEFAULT 1 CHECK (quantity >= 1),
    added_at     DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (cart_item_id),
    -- A product can appear only once per cart
    UNIQUE KEY uq_cart_product (cart_id, product_id),
    FOREIGN KEY (cart_id) REFERENCES Carts(cart_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
);

-- ----------------------------
--  5. Orders
--     Created at checkout; price_snapshot preserves the price at purchase time
-- ----------------------------
CREATE TABLE IF NOT EXISTS Orders (
    order_id        INT            NOT NULL AUTO_INCREMENT,
    user_id         INT            NOT NULL,
    product_id      INT            NOT NULL,
    quantity        INT            NOT NULL CHECK (quantity >= 1),
    price_snapshot  DECIMAL(10,2)  NOT NULL COMMENT 'Unit price at time of purchase',
    total_amount    DECIMAL(12,2)  GENERATED ALWAYS AS (quantity * price_snapshot) STORED,
    status          ENUM('pending', 'confirmed', 'shipped', 'delivered', 'cancelled')
                                   NOT NULL DEFAULT 'confirmed',
    ordered_at      DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (order_id),
    FOREIGN KEY (user_id) REFERENCES Users(user_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    INDEX idx_orders_user (user_id),
    INDEX idx_orders_product (product_id)
);
