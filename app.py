"""
SwiftCart — Flask Web Application (Oracle Edition)
====================================================
Run:  python app.py
Open: http://127.0.0.1:5000
"""

import oracledb
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = "swiftcart_oracle_2024"

# ─── Oracle DB Configuration ──────────────────────────────────────────────────
DB_USER     = "system"
DB_PASSWORD = "sqlsum"
DB_DSN      = "localhost/XE"


def get_db():
    return oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=DB_DSN)


def rows_to_dicts(cursor):
    cols = [d[0].lower() for d in cursor.description]
    return [dict(zip(cols, row)) for row in cursor.fetchall()]


def row_to_dict(cursor, row):
    cols = [d[0].lower() for d in cursor.description]
    return dict(zip(cols, row))


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    products = []
    try:
        conn   = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT product_id, name, description, price, stock_qty, category "
            "FROM Products ORDER BY category, name"
        )
        products = rows_to_dicts(cursor)

        # ⭐ attach reviews to each product
        for p in products:
            cursor.execute(
                "SELECT rating, review_text FROM Reviews WHERE product_id = :pid",
                {"pid": p["product_id"]}
            )
            p["reviews"] = rows_to_dicts(cursor)

        cursor.close()
        conn.close()

    except oracledb.Error as e:
        flash(f"Database error: {e}", "error")

    # 🔍 SEARCH
    query = request.args.get('q')
    if query:
        products = [p for p in products if query.lower() in p['name'].lower()]

    cart = session.get("cart", {})
    return render_template("index.html", products=products, cart=cart)


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    qty  = int(request.form.get("quantity", 1))
    cart = session.get("cart", {})
    key  = str(product_id)
    cart[key] = cart.get(key, 0) + qty
    session["cart"] = cart
    flash("Item added to cart!", "success")
    return redirect(url_for("index"))


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/cart")
def cart():
    cart_session = session.get("cart", {})
    items        = []
    grand_total  = 0.0

    if cart_session:
        try:
            conn   = get_db()
            cursor = conn.cursor()
            ids    = list(cart_session.keys())
            binds  = [f":{i+1}" for i in range(len(ids))]
            cursor.execute(
                f"SELECT product_id, name, price, stock_qty FROM Products "
                f"WHERE product_id IN ({','.join(binds)})",
                ids
            )
            for row in cursor.fetchall():
                d       = row_to_dict(cursor, row)
                qty     = cart_session[str(d["product_id"])]
                subtotal = float(d["price"]) * qty
                items.append({**d, "qty": qty, "subtotal": subtotal})
                grand_total += subtotal
            cursor.close()
            conn.close()
        except oracledb.Error as e:
            flash(f"Database error: {e}", "error")

    return render_template("cart.html", items=items, grand_total=grand_total)


@app.route("/checkout", methods=["POST"])
def checkout():
    cart_session = session.get("cart", {})
    coupon = request.form.get("coupon", "").strip().upper()
    discount = 0
    if not cart_session:
        flash("Your cart is empty.", "error")
        return redirect(url_for("cart"))

    user_id = 1
    conn    = None
    orders  = []
    error   = None

    try:
        conn   = get_db()
        cursor = conn.cursor()

        for product_id_str, requested_qty in cart_session.items():
            pid = int(product_id_str)

            cursor.execute(
                "SELECT product_id, name, price, stock_qty "
                "FROM Products WHERE product_id = :1 FOR UPDATE",
                [pid]
            )
            row = cursor.fetchone()
            if row is None:
                raise ValueError(f"Product ID {pid} not found.")
            p = row_to_dict(cursor, row)

            if p["stock_qty"] < requested_qty:
                raise ValueError(
                    f"'{p['name']}' only has {p['stock_qty']} unit(s) left "
                    f"but you requested {requested_qty}."
                )

            cursor.execute(
                "UPDATE Products SET stock_qty = stock_qty - :1 WHERE product_id = :2",
                [requested_qty, pid]
            )

            order_id_var = cursor.var(int)
            cursor.execute(
                "INSERT INTO Orders (user_id, product_id, quantity, price_snapshot, status) "
                "VALUES (:1, :2, :3, :4, 'confirmed') RETURNING order_id INTO :5",
                [user_id, pid, requested_qty, float(p["price"]), order_id_var]
            )

            orders.append({
                "order_id": order_id_var.getvalue()[0],
                "name":     p["name"],
                "qty":      requested_qty,
                "price":    float(p["price"]),
                "subtotal": float(p["price"]) * requested_qty,
            })

        cursor.execute(
            "UPDATE Carts SET status='checked_out' WHERE user_id=:1 AND status='active'",
            [user_id]
        )

        conn.commit()
        session.pop("cart", None)
        cursor.close()

    except (ValueError, oracledb.Error) as e:
        if conn:
            conn.rollback()
        error = str(e)

    finally:
        if conn:
            conn.close()

    total = sum(o["subtotal"] for o in orders)
    if coupon == "SWIFT20":
        discount = 0.2 * total
        total = total - discount
        return render_template("order_confirm.html", orders=orders, total=total, discount=discount, coupon=coupon, error=error)


@app.route("/cart/clear", methods=["POST"])
def clear_cart():
    session.pop("cart", None)
    return redirect(url_for("index"))


# ─── Wishlist ─────────────────────────────────────────────

@app.route("/wishlist")
def wishlist():
    wishlist_session = session.get("wishlist", {})
    items = []

    if wishlist_session:
        try:
            conn = get_db()
            cursor = conn.cursor()

            ids = list(wishlist_session.keys())
            binds = [f":{i+1}" for i in range(len(ids))]

            cursor.execute(
                f"SELECT product_id, name, price FROM Products WHERE product_id IN ({','.join(binds)})",
                ids
            )

            for row in cursor.fetchall():
                d = row_to_dict(cursor, row)
                items.append(d)

            cursor.close()
            conn.close()

        except oracledb.Error as e:
            flash(f"Database error: {e}", "error")

    return render_template("wishlist.html", items=items)


@app.route("/wishlist/add/<int:product_id>", methods=["POST"])
def add_to_wishlist(product_id):
    wishlist = session.get("wishlist", {})
    wishlist[str(product_id)] = True
    session["wishlist"] = wishlist
    flash("Added to wishlist ❤️", "success")
    return redirect(url_for("index"))


@app.route("/wishlist/remove/<int:product_id>", methods=["POST"])
def remove_from_wishlist(product_id):
    wishlist = session.get("wishlist", {})
    wishlist.pop(str(product_id), None)
    session["wishlist"] = wishlist
    return redirect(url_for("wishlist"))


# ─── Order History ─────────────────────────────────────────

@app.route("/history")
def history():
    orders = []

    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT o.order_id, p.name, o.quantity, o.price_snapshot
            FROM Orders o
            JOIN Products p ON o.product_id = p.product_id
            ORDER BY o.order_id DESC
        """)

        for row in cursor.fetchall():
            d = row_to_dict(cursor, row)
            orders.append(d)

        cursor.close()
        conn.close()

    except oracledb.Error as e:
        flash(f"Database error: {e}", "error")

    return render_template("history.html", orders=orders)


# ─── Reviews ─────────────────────────────────────────

@app.route("/review/add/<int:product_id>", methods=["POST"])
def add_review(product_id):
    rating = request.form.get("rating")
    comment = request.form.get("comment")

    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO Reviews (product_id, rating, review_text) VALUES (:1, :2, :3)",
            [product_id, rating, comment]
        )

        conn.commit()
        cursor.close()
        conn.close()

        flash("Review added ⭐", "success")

    except oracledb.Error as e:
        flash(f"Error: {e}", "error")

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
