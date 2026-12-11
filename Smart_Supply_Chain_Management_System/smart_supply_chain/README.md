# Smart Supply Chain Management System

A simple web application to manage products, suppliers, sales, purchase orders
and shipments, with automatic demand forecasting and reorder suggestions.

## Requirements
Python 3.8 or newer. No extra packages are needed.

## How to run
1. Unzip the folder and open a terminal inside `smart_supply_chain`.
2. Run `python app.py` (on some systems `python3 app.py`).
3. Open http://127.0.0.1:8000 in your browser.

Run tests with `python -m unittest discover tests`.
To reset the demo data, stop the app and delete `supply_chain.db`.

## Modules
- Dashboard: totals, stock value, reorder alerts
- Inventory: products and stock levels
- Suppliers: contact and delivery (lead) time
- Sales: reduces stock automatically
- Orders: Ordered -> Shipped -> Delivered (delivery adds stock)

## Smart logic (smart.py)
- Daily demand = weighted average of the last 14 days (recent days count more)
- Reorder point = demand x (lead time + 3 safety days)
- A product needs reorder when stock + incoming orders <= reorder point
- Suggested quantity covers lead time + safety days + 14 more days

This is a statistical forecast, not a machine learning model.

## Files
- app.py        web server and API
- database.py   tables and demo data (SQLite)
- services.py   business actions and input checks
- smart.py      forecast and reorder logic
- static/       web page (HTML, CSS, JavaScript)
- tests/        automated tests

## Limitations and future scope
No login or user roles; for local use only. Possible additions: authentication,
machine learning forecasting, charts, GPS shipment tracking, email alerts.
