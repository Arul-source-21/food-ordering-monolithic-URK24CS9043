# FoodExpress — Online Food Ordering Application

**Name:** Arul Prakash M  
**Register number:** URK24CS9043  
**Course:** DevOps (24CS2019)  
**Assignment:** 1 — Monolithic Architecture

## Overview
FoodExpress is an academic food ordering application built using Python Flask, HTML, CSS, JavaScript and SQLite. All backend modules run in a single Flask application and share one database.

## Features
- User registration, login and profile updates
- Restaurant listings and information updates
- Food menus, descriptions, prices and menu updates
- Shopping cart with quantity changes and removal
- Order placement and order history
- Simulated UPI, card and cash-on-delivery payments
- Order status tracking
- Delivery agent assignment and status updates

## Run locally
Requires Python 3 and pip. From the project root:

```bash
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The database is initialized automatically. Register a demo account and log in before placing orders. The delivery desk uses the academic demo manager key `demo-manager` unless overridden with the `MANAGER_KEY` environment variable.

## Architecture
![Monolithic architecture](diagrams/monolithic-architecture.png)

See [architecture explanation](documentation/architecture-explanation.md) for module and database details.

## Demonstration
Register and log in, browse a restaurant menu, add items to the cart, place an order, assign an agent in the delivery desk, and advance the status to Delivered. Verify the result in My orders. Restaurant and menu updates are available through authenticated manager APIs if the Part D routes have been added.

## Limitations
This is a local academic prototype. Payments are simulated; no real payment details should be entered. The default manager key and Flask debug server are not suitable for production. Execution screenshots and local test results should be added after verification.
