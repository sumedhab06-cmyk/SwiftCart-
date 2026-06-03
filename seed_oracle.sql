-- ==============================================================
--  SwiftCart — Oracle Seed Data
--  Run AFTER schema_oracle.sql:
--      sqlplus user/password@localhost/XEPDB1 @seed_oracle.sql
-- ==============================================================

SET ECHO ON
WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK;

-- Demo user
INSERT INTO Users (username, email, password_hash, full_name)
VALUES ('demo_user', 'demo@swiftcart.com', 'hashed_pw_placeholder', 'Demo User');

-- Products (10 items across categories)
INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Wireless Headphones', 'Noise-cancelling Bluetooth 5.3 headphones', 2999.00, 15, 'Electronics');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('USB-C Hub 7-in-1', 'HDMI, USB-A x3, SD card, PD 100W charging', 799.00, 30, 'Electronics');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Mechanical Keyboard', 'TKL layout, red switches, RGB backlight', 3499.00, 8, 'Electronics');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Cotton Crew Tee', 'Premium 200gsm combed cotton, unisex fit', 499.00, 50, 'Clothing');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Denim Jacket', 'Classic slim-fit, stonewash finish', 1799.00, 12, 'Clothing');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Python Cookbook', 'Practical recipes for modern Python 3.12', 649.00, 20, 'Books');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Clean Code', 'Robert C. Martin - timeless engineering guide', 599.00, 5, 'Books');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Instant Oats 1kg', 'Whole grain rolled oats, zero additives', 189.00, 100, 'Food');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Dark Chocolate 70%', 'Single-origin Ecuador cacao, 100g bar', 220.00, 60, 'Food');

INSERT INTO Products (name, description, price, stock_qty, category)
VALUES ('Ergonomic Chair', 'Lumbar support, adjustable armrests, mesh back', 12999.00, 3, 'Furniture');

-- Active cart for demo user
INSERT INTO Carts (user_id, status)
SELECT user_id, 'active' FROM Users WHERE username = 'demo_user';

COMMIT;

PROMPT ============================================
PROMPT  Seed data inserted successfully.
PROMPT ============================================
