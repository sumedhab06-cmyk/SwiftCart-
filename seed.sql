-- =============================================================
--  SwiftCart — Sample Seed Data
--  Run AFTER schema.sql:  mysql -u root -p swiftcart < seed.sql
-- =============================================================

USE swiftcart;

-- Demo user (password_hash is a stand-in — use bcrypt in production)
INSERT INTO Users (username, email, password_hash, full_name) VALUES
  ('demo_user', 'demo@swiftcart.com', 'hashed_password_here', 'Demo User');

-- Sample products across several categories
INSERT INTO Products (name, description, price, stock_qty, category) VALUES
  ('Wireless Headphones',  'Noise-cancelling Bluetooth 5.3 headphones',       2999.00,  15, 'Electronics'),
  ('USB-C Hub 7-in-1',     'HDMI, USB-A x3, SD, PD 100W charging',             799.00,  30, 'Electronics'),
  ('Mechanical Keyboard',  'TKL layout, red switches, RGB backlight',          3499.00,   8, 'Electronics'),
  ('Cotton Crew Tee',      'Premium 200gsm combed cotton, unisex fit',          499.00,  50, 'Clothing'),
  ('Denim Jacket',         'Classic slim-fit, stonewash finish',               1799.00,  12, 'Clothing'),
  ('Python Cookbook',      'Practical recipes for modern Python 3.12',          649.00,  20, 'Books'),
  ('Clean Code',           'Robert C. Martin — timeless engineering guide',     599.00,   5, 'Books'),
  ('Instant Oats 1kg',     'Whole grain rolled oats, zero additives',           189.00, 100, 'Food'),
  ('Dark Chocolate 70%',   'Single-origin Ecuador cacao, 100g bar',            220.00,  60, 'Food'),
  ('Ergonomic Chair',      'Lumbar support, adjustable armrests, mesh back',  12999.00,   3, 'Furniture');

-- One active cart for the demo user
INSERT INTO Carts (user_id, status) VALUES (1, 'active');
