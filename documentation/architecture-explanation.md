# FoodExpress — Architecture Explanation

Arul Prakash M | URK24CS9043 | DevOps Assignment 1

## 1. Objective
Develop an online food ordering system using a monolithic architecture, integrating the frontend, Flask backend and a shared SQLite database.

## 2. Architecture
The browser displays the HTML/CSS/JavaScript interface. JavaScript sends HTTP requests to Flask routes. A single application (`app.py`, port 5000) handles authentication, business logic and database operations. The modules are deployed together rather than as independent services.

![Architecture](../diagrams/monolithic-architecture.png)

## 3. Application modules
| Module | Implementation |
|---|---|
| User management | Registration, hashed passwords, session login, profile updates |
| Restaurant management | Restaurant retrieval; manager-authorized update API (Part D) |
| Menu management | Restaurant-specific food listings; manager-authorized update API (Part D) |
| Shopping cart | Add, remove and update quantities for the logged-in user |
| Order management | Create orders and order items from the cart |
| Payment management | Simulate UPI/card payment or pending cash on delivery |
| Order tracking | Retrieve order history and delivery status |
| Delivery management | Assign agents and advance order status sequentially |

## 4. Database
SQLite stores six related tables: users, restaurants, menu, cart, orders and order_items. Foreign keys link customers, food items and orders. Payment and delivery information are stored in the orders table. Parameterized SQL queries are used for database operations.

## 5. Internal communication
During checkout, `place_order()` calls `process_payment()` and `cart_items()` directly within the same Python application. It calculates the total, inserts the order and order items, and clears the cart in a database transaction. Delivery updates modify the same order record used by the tracking module. No separate service-to-service HTTP calls are required.

## 6. Execution and testing
Run `python app.py` and open `http://127.0.0.1:5000`. Verify registration, login, menu retrieval, cart changes, checkout, payment status, tracking, agent assignment and database persistence. Test manager update endpoints and unauthorized access. Save actual execution screenshots in `screenshots/`. Test outcomes must be recorded after local execution; this document does not certify that tests passed.

## 7. Advantages and limitations
A monolith is straightforward to develop, run and deploy for a small project. Internal calls and a shared database simplify coordination. However, modules cannot be independently deployed or scaled, and a server failure can affect the entire application. This implementation is an academic prototype with simulated payments and demo manager authentication.
