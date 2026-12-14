
from flask import Flask, render_template, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from pathlib import Path
from contextlib import contextmanager
import sqlite3
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(32))

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "database" / "foodexpress.db"

STAGES = ["Placed", "Preparing", "Out for delivery", "Delivered"]


# DATABASE CONNECTION

@contextmanager
def get_db():
    DATABASE.parent.mkdir(exist_ok=True)

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():

    with get_db() as db:

        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            cuisine TEXT NOT NULL,
            icon TEXT
        );

        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY,
            restaurant_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            icon TEXT,
            FOREIGN KEY (restaurant_id)
                REFERENCES restaurants(id)
        );

        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            menu_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            UNIQUE(user_id, menu_id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (menu_id) REFERENCES menu(id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            total REAL NOT NULL,
            address TEXT NOT NULL,
            payment_method TEXT NOT NULL,
            payment_status TEXT NOT NULL,
            status TEXT DEFAULT 'Placed',
            agent TEXT DEFAULT 'Not assigned',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            menu_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (menu_id) REFERENCES menu(id)
        );
        """)

        restaurants = [
            (1, "Spice Route", "South Indian", "🍛"),
            (2, "Pizza Corner", "Italian", "🍕"),
            (3, "Burger Hub", "Fast Food", "🍔")
        ]

        db.executemany("""
            INSERT OR IGNORE INTO restaurants
            VALUES (?, ?, ?, ?)
        """, restaurants)

        foods = [
            (1, 1, "Chicken Biryani", "Spiced rice and chicken", 180, "🍗"),
            (2, 1, "Masala Dosa", "Crispy dosa with potato filling", 90, "🥞"),
            (3, 1, "Paneer Curry", "Paneer in rich gravy", 160, "🍛"),
            (4, 2, "Margherita Pizza", "Classic cheese pizza", 220, "🍕"),
            (5, 2, "Farmhouse Pizza", "Pizza with fresh vegetables", 290, "🍕"),
            (6, 2, "Garlic Bread", "Toasted garlic bread", 110, "🥖"),
            (7, 3, "Classic Burger", "Burger with fresh vegetables", 130, "🍔"),
            (8, 3, "French Fries", "Crispy potato fries", 80, "🍟"),
            (9, 3, "Chocolate Shake", "Creamy chocolate milkshake", 120, "🥤")
        ]

        db.executemany("""
            INSERT OR IGNORE INTO menu
            VALUES (?, ?, ?, ?, ?, ?)
        """, foods)


def error(message, code=400):
    return jsonify({"error": message}), code


def login_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return error("Please login first", 401)

        return func(*args, **kwargs)

    return wrapper


# HOME PAGE

@app.route("/")
def home():
    return render_template("FoodExpress.html")


# MODULE 1: USER MANAGEMENT

@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not name or "@" not in email:
        return error("Enter a valid name and email")

    if not isinstance(password, str) or len(password) < 6:
        return error("Password must contain at least 6 characters")

    try:
        with get_db() as db:

            db.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, generate_password_hash(password)))

    except sqlite3.IntegrityError:
        return error("Email already registered")

    return jsonify({"message": "Registration successful"}), 201


@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    with get_db() as db:

        user = db.execute("""
            SELECT * FROM users WHERE email = ?
        """, (email,)).fetchone()

    if not user or not isinstance(password, str):
        return error("Invalid credentials", 401)

    if not check_password_hash(user["password"], password):
        return error("Invalid credentials", 401)

    session.clear()
    session["user_id"] = user["id"]

    return jsonify({
        "message": "Login successful",
        "name": user["name"],
        "email": user["email"]
    })


@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({"message": "Logged out successfully"})


@app.route("/api/profile", methods=["GET", "PUT"])
@login_required
def profile():

    with get_db() as db:

        if request.method == "PUT":

            data = request.get_json(silent=True) or {}
            name = str(data.get("name", "")).strip()

            if not name:
                return error("Name is required")

            db.execute("""
                UPDATE users SET name = ? WHERE id = ?
            """, (name, session["user_id"]))

        user = db.execute("""
            SELECT id, name, email FROM users WHERE id = ?
        """, (session["user_id"],)).fetchone()

    if not user:
        session.clear()
        return error("User not found", 404)

    return jsonify(dict(user))


# MODULE 2: RESTAURANT MANAGEMENT

@app.route("/api/restaurants")
def restaurants():

    with get_db() as db:

        rows = db.execute("""
            SELECT * FROM restaurants
        """).fetchall()

    return jsonify([dict(row) for row in rows])


# MODULE 3: MENU MANAGEMENT

@app.route("/api/menu/<int:restaurant_id>")
def menu(restaurant_id):

    with get_db() as db:

        rows = db.execute("""
            SELECT * FROM menu
            WHERE restaurant_id = ?
        """, (restaurant_id,)).fetchall()

    return jsonify([dict(row) for row in rows])


# MODULE 4: SHOPPING CART

def cart_items(db, user_id):

    rows = db.execute("""
        SELECT cart.id, cart.menu_id, menu.name,
               menu.price, cart.quantity, menu.icon
        FROM cart
        JOIN menu ON cart.menu_id = menu.id
        WHERE cart.user_id = ?
    """, (user_id,)).fetchall()

    return [dict(row) for row in rows]


@app.route("/api/cart", methods=["GET", "POST"])
@login_required
def cart():

    user_id = session["user_id"]

    with get_db() as db:

        if request.method == "POST":

            data = request.get_json(silent=True) or {}

            try:
                menu_id = int(data["menu_id"])
                quantity = int(data["quantity"])
            except (KeyError, ValueError, TypeError):
                return error("Invalid cart details")

            if not 0 <= quantity <= 99:
                return error("Quantity must be between 0 and 99")

            item = db.execute("""
                SELECT id FROM menu WHERE id = ?
            """, (menu_id,)).fetchone()

            if not item:
                return error("Food item not found", 404)

            if quantity == 0:

                db.execute("""
                    DELETE FROM cart
                    WHERE user_id = ? AND menu_id = ?
                """, (user_id, menu_id))

            else:

                db.execute("""
                    INSERT INTO cart (user_id, menu_id, quantity)
                    VALUES (?, ?, ?)
                    ON CONFLICT(user_id, menu_id)
                    DO UPDATE SET quantity = excluded.quantity
                """, (user_id, menu_id, quantity))

        items = cart_items(db, user_id)

    subtotal = sum(
        item["price"] * item["quantity"]
        for item in items
    )

    delivery_fee = 40 if items else 0

    return jsonify({
        "items": items,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": subtotal + delivery_fee
    })


# MODULE 5: ORDER MANAGEMENT
# MODULE 6: PAYMENT MANAGEMENT

def process_payment(method):

    if method == "Cash on delivery":
        return "Pending"

    if method in ["UPI", "Card"]:
        return "Paid (Simulated)"

    return None


@app.route("/api/orders", methods=["POST"])
@login_required
def place_order():

    data = request.get_json(silent=True) or {}

    address = str(data.get("address", "")).strip()
    method = data.get("payment_method", "")

    if len(address) < 5:
        return error("Enter a valid delivery address")

    payment_status = process_payment(method)

    if payment_status is None:
        return error("Invalid payment method")

    user_id = session["user_id"]

    with get_db() as db:

        db.execute("BEGIN IMMEDIATE")

        items = cart_items(db, user_id)

        if not items:
            return error("Your cart is empty")

        total = sum(
            item["price"] * item["quantity"]
            for item in items
        ) + 40

        cursor = db.execute("""
            INSERT INTO orders
            (user_id, total, address, payment_method, payment_status)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, total, address, method, payment_status))

        order_id = cursor.lastrowid

        for item in items:

            db.execute("""
                INSERT INTO order_items
                (order_id, menu_id, quantity, price)
                VALUES (?, ?, ?, ?)
            """, (
                order_id,
                item["menu_id"],
                item["quantity"],
                item["price"]
            ))

        db.execute("""
            DELETE FROM cart WHERE user_id = ?
        """, (user_id,))

    return jsonify({
        "message": "Order placed successfully",
        "order_id": order_id,
        "total": total,
        "payment_status": payment_status
    }), 201


# MODULE 7: ORDER TRACKING

def order_details(db, rows):

    result = []

    for row in rows:

        order = dict(row)

        items = db.execute("""
            SELECT menu.name, order_items.quantity,
                   order_items.price
            FROM order_items
            JOIN menu ON order_items.menu_id = menu.id
            WHERE order_items.order_id = ?
        """, (order["id"],)).fetchall()

        order["items"] = [dict(item) for item in items]
        result.append(order)

    return result


@app.route("/api/orders", methods=["GET"])
@login_required
def get_orders():

    with get_db() as db:

        rows = db.execute("""
            SELECT * FROM orders
            WHERE user_id = ?
            ORDER BY id DESC
        """, (session["user_id"],)).fetchall()

        return jsonify(order_details(db, rows))


@app.route("/api/tracking/<int:order_id>")
@login_required
def tracking(order_id):

    with get_db() as db:

        order = db.execute("""
            SELECT id, status, agent, payment_status
            FROM orders
            WHERE id = ? AND user_id = ?
        """, (order_id, session["user_id"])).fetchone()

    if not order:
        return error("Order not found", 404)

    return jsonify(dict(order))


# MODULE 8: DELIVERY MANAGEMENT

def manager_allowed():

    return request.headers.get("X-Manager-Key") == os.environ.get(
        "MANAGER_KEY", "demo-manager"
    )


@app.route("/api/delivery", methods=["GET"])
@login_required
def delivery_orders():

    if not manager_allowed():
        return error("Invalid manager key", 403)

    with get_db() as db:

        rows = db.execute("""
            SELECT * FROM orders ORDER BY id DESC
        """).fetchall()

        return jsonify(order_details(db, rows))


@app.route("/api/delivery/<int:order_id>", methods=["PUT"])
@login_required
def update_delivery(order_id):

    if not manager_allowed():
        return error("Invalid manager key", 403)

    data = request.get_json(silent=True) or {}

    with get_db() as db:

        order = db.execute("""
            SELECT * FROM orders WHERE id = ?
        """, (order_id,)).fetchone()

        if not order:
            return error("Order not found", 404)

        if order["status"] == "Delivered":
            return error("Order already delivered")

        agent = data.get("agent", order["agent"])
        status = data.get("status", order["status"])

        if agent not in ["Arun", "Kumar", "Priya", "Not assigned"]:
            return error("Invalid delivery agent")

        current_stage = STAGES.index(order["status"])

        if status not in STAGES:
            return error("Invalid order status")

        if STAGES.index(status) not in [
            current_stage, current_stage + 1
        ]:
            return error("Invalid status transition")

        if status in ["Out for delivery", "Delivered"]:
            if agent == "Not assigned":
                return error("Assign a delivery agent first")

        payment_status = order["payment_status"]

        if status == "Delivered":
            if order["payment_method"] == "Cash on delivery":
                payment_status = "Paid (Simulated)"

        db.execute("""
            UPDATE orders
            SET agent = ?, status = ?, payment_status = ?
            WHERE id = ?
        """, (agent, status, payment_status, order_id))

    return jsonify({"message": "Delivery updated successfully"})
# RESTAURANT MANAGEMENT - UPDATE

@app.route("/api/restaurants/<int:restaurant_id>", methods=["PUT"])
@login_required
def update_restaurant(restaurant_id):

    if not manager_allowed():
        return error("Invalid manager key", 403)

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    cuisine = str(data.get("cuisine", "")).strip()

    if not name or not cuisine:
        return error("Name and cuisine are required")

    with get_db() as db:

        cursor = db.execute("""
            UPDATE restaurants
            SET name = ?, cuisine = ?
            WHERE id = ?
        """, (name, cuisine, restaurant_id))

        if cursor.rowcount == 0:
            return error("Restaurant not found", 404)

    return jsonify({
        "message": "Restaurant updated successfully"
    })


# MENU MANAGEMENT - UPDATE

@app.route("/api/menu/item/<int:menu_id>", methods=["PUT"])
@login_required
def update_menu(menu_id):

    if not manager_allowed():
        return error("Invalid manager key", 403)

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    description = str(data.get("description", "")).strip()

    try:
        price = float(data["price"])
    except (KeyError, ValueError, TypeError):
        return error("Invalid price")

    if not name or not 0 < price <= 100000:
        return error("Invalid food details")

    with get_db() as db:

        cursor = db.execute("""
            UPDATE menu
            SET name = ?, description = ?, price = ?
            WHERE id = ?
        """, (name, description, price, menu_id))

        if cursor.rowcount == 0:
            return error("Food item not found", 404)

    return jsonify({
        "message": "Menu updated successfully"
    })


# APPLICATION EXECUTION

if __name__ == "__main__":

    init_db()

    print("FoodExpress database initialized")
    print("Starting monolithic Flask application")

    app.run(debug=True, port=5000)
