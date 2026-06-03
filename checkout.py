"""
SwiftCart — Checkout Transaction Script
========================================
Demonstrates ACID-compliant checkout using MySQL transactions with
mysql-connector-python.

Install dependency:
    pip install mysql-connector-python

Usage:
    python checkout.py
"""

import mysql.connector
from mysql.connector import Error


# ─── DB configuration ────────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "port":     3306,
    "database": "swiftcart",
    "user":     "root",          # ← change to your MySQL username
    "password": "your_password", # ← change to your MySQL password
}


# ─── Helper ──────────────────────────────────────────────────────────────────
def get_connection():
    """Return a MySQL connection with autocommit disabled."""
    conn = mysql.connector.connect(**DB_CONFIG)
    conn.autocommit = False   # we manage transactions manually
    return conn


# ─── Core checkout function ───────────────────────────────────────────────────
def checkout(user_id: int, product_id: int, requested_qty: int) -> dict:
    """
    Atomically:
      1. Verify the product exists and has sufficient stock.
      2. Deduct stock from Products.
      3. Insert a row in Orders with a price snapshot.
      4. Mark the user's active Cart as 'checked_out' (if one exists).

    Returns a dict with keys: success (bool), order_id (int|None), message (str).

    If stock is insufficient the entire transaction is rolled back,
    preserving inventory integrity (ACID compliance).
    """

    result = {"success": False, "order_id": None, "message": ""}
    conn   = None
    cursor = None

    try:
        conn   = get_connection()
        cursor = conn.cursor(dictionary=True)

        # ── BEGIN TRANSACTION (implicit; autocommit=False) ─────────────────
        # Step 1 – Lock the product row with FOR UPDATE to prevent race
        #          conditions in concurrent checkouts.
        cursor.execute(
            """
            SELECT product_id, name, price, stock_qty
            FROM   Products
            WHERE  product_id = %s
            FOR UPDATE
            """,
            (product_id,)
        )
        product = cursor.fetchone()

        if product is None:
            raise ValueError(f"Product with id={product_id} does not exist.")

        available_stock = product["stock_qty"]
        price_snapshot  = product["price"]

        # Step 2 – Stock check
        if available_stock < requested_qty:
            raise ValueError(
                f"Insufficient stock for '{product['name']}'. "
                f"Requested: {requested_qty}, Available: {available_stock}."
            )

        # Step 3 – Deduct stock
        cursor.execute(
            """
            UPDATE Products
            SET    stock_qty = stock_qty - %s
            WHERE  product_id = %s
            """,
            (requested_qty, product_id)
        )

        # Step 4 – Create the order (price_snapshot freezes current price)
        cursor.execute(
            """
            INSERT INTO Orders (user_id, product_id, quantity, price_snapshot, status)
            VALUES (%s, %s, %s, %s, 'confirmed')
            """,
            (user_id, product_id, requested_qty, price_snapshot)
        )
        new_order_id = cursor.lastrowid

        # Step 5 – Mark active cart as checked_out (optional but good practice)
        cursor.execute(
            """
            UPDATE Carts
            SET    status = 'checked_out'
            WHERE  user_id = %s AND status = 'active'
            """,
            (user_id,)
        )

        # ── COMMIT ────────────────────────────────────────────────────────
        conn.commit()

        result["success"]  = True
        result["order_id"] = new_order_id
        result["message"]  = (
            f"Checkout successful! Order #{new_order_id} placed for "
            f"{requested_qty}x '{product['name']}' "
            f"@ ₹{price_snapshot:.2f} each. "
            f"Total: ₹{float(price_snapshot) * requested_qty:.2f}"
        )

    except ValueError as ve:
        # Business-logic failure → ROLLBACK
        if conn:
            conn.rollback()
        result["message"] = f"[Checkout Failed] {ve}"

    except Error as db_err:
        # Database-level failure → ROLLBACK
        if conn:
            conn.rollback()
        result["message"] = f"[Database Error] {db_err}"

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

    return result


# ─── Demo ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # --- Scenario 1: Successful checkout ---
    print("=" * 55)
    print("Scenario 1 — Normal checkout (qty = 2, assume stock ≥ 2)")
    outcome = checkout(user_id=1, product_id=1, requested_qty=2)
    print("Success :", outcome["success"])
    print("Order ID:", outcome["order_id"])
    print("Message :", outcome["message"])

    print()

    # --- Scenario 2: Insufficient stock (triggers rollback) ---
    print("=" * 55)
    print("Scenario 2 — Insufficient stock (qty = 9999)")
    outcome = checkout(user_id=1, product_id=1, requested_qty=9999)
    print("Success :", outcome["success"])
    print("Order ID:", outcome["order_id"])
    print("Message :", outcome["message"])
    print("=" * 55)
