-- SwiftCart: Oracle DDL Schema
-- Run: & "C:\app\perso\product\21c\dbhomeXE\BIN\sqlplus.exe" swiftcart/swiftcart123@localhost/XEPDB1 "@schema_oracle.sql"

SET ECHO ON
SET FEEDBACK ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK;

-- Clean up existing tables (safe to re-run)
BEGIN EXECUTE IMMEDIATE 'DROP TABLE Orders     CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE Cart_Items CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE Carts      CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE Products   CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE Users      CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- 1. Users
CREATE TABLE Users (
    user_id       NUMBER(10)    GENERATED ALWAYS AS IDENTITY,
    username      VARCHAR2(50)  NOT NULL,
    email         VARCHAR2(100) NOT NULL,
    password_hash VARCHAR2(255) NOT NULL,
    full_name     VARCHAR2(100),
    created_at    TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_users       PRIMARY KEY (user_id),
    CONSTRAINT uq_users_uname UNIQUE (username),
    CONSTRAINT uq_users_email UNIQUE (email)
);

-- 2. Products
CREATE TABLE Products (
    product_id  NUMBER(10)    GENERATED ALWAYS AS IDENTITY,
    name        VARCHAR2(150) NOT NULL,
    description VARCHAR2(4000),
    price       NUMBER(10,2)  NOT NULL,
    stock_qty   NUMBER(10)    DEFAULT 0 NOT NULL,
    category    VARCHAR2(80),
    created_at  TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_products        PRIMARY KEY (product_id),
    CONSTRAINT chk_products_price CHECK (price >= 0),
    CONSTRAINT chk_products_stock CHECK (stock_qty >= 0)
);

CREATE INDEX idx_products_category ON Products(category);

-- 3. Carts
CREATE TABLE Carts (
    cart_id    NUMBER(10)   GENERATED ALWAYS AS IDENTITY,
    user_id    NUMBER(10)   NOT NULL,
    status     VARCHAR2(20) DEFAULT 'active' NOT NULL,
    created_at TIMESTAMP    DEFAULT SYSTIMESTAMP NOT NULL,
    updated_at TIMESTAMP    DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_carts       PRIMARY KEY (cart_id),
    CONSTRAINT fk_carts_user  FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE,
    CONSTRAINT chk_carts_stat CHECK (status IN ('active','checked_out','abandoned'))
);

CREATE INDEX idx_carts_user ON Carts(user_id);

-- Trigger to auto-update updated_at on Carts
CREATE OR REPLACE TRIGGER trg_carts_updated_at
BEFORE UPDATE ON Carts
FOR EACH ROW
BEGIN
    :NEW.updated_at := SYSTIMESTAMP;
END;
/

-- 4. Cart_Items
CREATE TABLE Cart_Items (
    cart_item_id NUMBER(10) GENERATED ALWAYS AS IDENTITY,
    cart_id      NUMBER(10) NOT NULL,
    product_id   NUMBER(10) NOT NULL,
    quantity     NUMBER(10) DEFAULT 1 NOT NULL,
    added_at     TIMESTAMP  DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_cart_items   PRIMARY KEY (cart_item_id),
    CONSTRAINT uq_cart_product UNIQUE (cart_id, product_id),
    CONSTRAINT fk_ci_cart      FOREIGN KEY (cart_id)    REFERENCES Carts(cart_id)    ON DELETE CASCADE,
    CONSTRAINT fk_ci_product   FOREIGN KEY (product_id) REFERENCES Products(product_id),
    CONSTRAINT chk_ci_qty      CHECK (quantity >= 1)
);
CREATE TABLE Reviews (
    review_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id NUMBER,
    rating NUMBER(1),
    review_text VARCHAR2(500),
    created_at DATE DEFAULT SYSDATE,
    FOREIGN KEY (product_id) REFERENCES Products(product_id)
);
-- 5. Orders  (total_amount is a virtual/computed column)
CREATE TABLE Orders (
    order_id       NUMBER(10)   GENERATED ALWAYS AS IDENTITY,
    user_id        NUMBER(10)   NOT NULL,
    product_id     NUMBER(10)   NOT NULL,
    quantity       NUMBER(10)   NOT NULL,
    price_snapshot NUMBER(10,2) NOT NULL,
    total_amount   NUMBER(12,2) GENERATED ALWAYS AS (quantity * price_snapshot) VIRTUAL,
    status         VARCHAR2(20) DEFAULT 'confirmed' NOT NULL,
    ordered_at     TIMESTAMP    DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT pk_orders         PRIMARY KEY (order_id),
    CONSTRAINT fk_orders_user    FOREIGN KEY (user_id)    REFERENCES Users(user_id),
    CONSTRAINT fk_orders_product FOREIGN KEY (product_id) REFERENCES Products(product_id),
    CONSTRAINT chk_orders_qty    CHECK (quantity >= 1),
    CONSTRAINT chk_orders_status CHECK (status IN ('pending','confirmed','shipped','delivered','cancelled'))
);


CREATE INDEX idx_orders_user    ON Orders(user_id);
CREATE INDEX idx_orders_product ON Orders(product_id);

COMMIT;

PROMPT ============================================
PROMPT  SwiftCart schema created successfully.
PROMPT ============================================
