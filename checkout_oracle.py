"""
SwiftCart — Oracle Checkout Transaction Script
================================================
Uses python-oracledb (thin mode — no Oracle Client install needed).

Install:  pip install oracledb
Run:      python checkout_oracle.py
"""

import oracledb

# ─── DB Configuration ─────────────────────────────────────────────────────────
DB_USER     = "swiftcart"       # ← your Oracle username / schema
DB_PASSWORD = "your_password"   # ← your Oracle password
DB_DSN      = "localhost/XEPDB1"  # ← for Oracle XE 18c+; use "localhost/XE" for older


def get_connection():
    """Return an Oracle connection (thin mode, autocommit OFF by default)."""
    conn = oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=DB_DSN)
    return conn


def checkout(user_id: int, product_id: int, requested_qty: int) -> dict:
    """
    ACID-compliant checkout using Oracle transactions.
      1. SELECT … FOR UPDATE  → locks the product row
      2. Check stock_qty >= requested_qty
      3. UPDATE Products       → deduct stock
      4. INSERT INTO Orders    → price snapshot via RETURNING
      5. UPDATE Carts          → mark active cart as checked_out
      6. COMMIT on success  |  ROLLBACK on any failure
    """

    result = {"success": False, "order_id": None, "message": ""}
    conn   = None
    cursor = None

    try:
        conn   = get_connection()
        cursor = conn.cursor()

        # ── Step 1: Lock product row ────────────────────────────────────
        cursor.execute(
            """
            SELECT product_id, name, price, stock_qty
            FROM   Products
            WHERE  product_id = :1
            FOR UPDATE
            """,
            [product_id]
        )
        row = cursor.fetchone()

        if row is None:
            raise ValueError(f"Product with id={product_id} does not exist.")

        p_id, p_name, p_price, p_stock = row
        p_price = float(p_price)

        # ── Step 2: Stock check ─────────────────────────────────────────
        if p_stock < requested_qty:
            raise ValueError(
                f"Insufficient stock for '{p_name}'. "
                f"Requested: {requested_qty}, Available: {p_stock}."
            )

        # ── Step 3: Deduct stock ────────────────────────────────────────
        cursor.execute(
            "UPDATE Products SET stock_qty = stock_qty - :1 WHERE product_id = :2",
            [requested_qty, product_id]
        )

        # ── Step 4: Insert order — get new order_id via RETURNING ───────
        order_id_var = cursor.var(int)
        cursor.execute(
            """
            INSERT INTO Orders (user_id, product_id, quantity, price_snapshot, status)
            VALUES (:1, :2, :3, :4, 'confirmed')
            RETURNING order_id INTO :5
            """,
            [user_id, product_id, requested_qty, p_price, order_id_var]
        )
        new_order_id = order_id_var.getvalue()[0]

        # ── Step 5: Mark active cart as checked_out ─────────────────────
        cursor.execute(
            """
            UPDATE Carts SET status = 'checked_out'
            WHERE  user_id = :1 AND status = 'active'
            """,
            [user_id]
        )

        # ── COMMIT ──────────────────────────────────────────────────────
        conn.commit()

        result["success"]  = True
        result["order_id"] = new_order_id
        result["message"]  = (
            f"Checkout successful! Order #{new_order_id} placed — "
            f"{requested_qty}× '{p_name}' "
            f"@ ₹{p_price:.2f} each. "
            f"Total: ₹{p_price * requested_qty:.2f}"
        )

    except ValueError as ve:
        if conn:
            conn.rollback()          # ← ROLLBACK on business-logic failure
        result["message"] = f"[Checkout Failed] {ve}"

    except oracledb.Error as db_err:
        if conn:
            conn.rollback()          # ← ROLLBACK on DB error
        result["message"] = f"[Oracle DB Error] {db_err}"

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()

    return result


# ─── Demo ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("Scenario 1 — Normal checkout (qty=2)")
    out = checkout(user_id=1, product_id=1, requested_qty=2)
    print("Success :", out["success"])
    print("Order ID:", out["order_id"])
    print("Message :", out["message"])

    print()

    print("=" * 55)
    print("Scenario 2 — Insufficient stock → ROLLBACK (qty=9999)")
    out = checkout(user_id=1, product_id=1, requested_qty=9999)
    print("Success :", out["success"])
    print("Order ID:", out["order_id"])
    print("Message :", out["message"])
    print("=" * 55)
