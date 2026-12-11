"""Web server. Run:  python app.py   then open http://127.0.0.1:8000"""
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import database
import services
import smart

PORT = 8000
STATIC = Path(__file__).parent / "static"
FILES = {"/": ("index.html", "text/html"),
         "/style.css": ("style.css", "text/css"),
         "/script.js": ("script.js", "application/javascript")}


def dashboard(conn):
    products = smart.analyse(conn)
    suppliers = [dict(r) for r in conn.execute("SELECT * FROM suppliers ORDER BY id")]
    orders = [dict(r) for r in conn.execute(
        "SELECT o.*, p.name AS product FROM orders o "
        "JOIN products p ON p.id = o.product_id ORDER BY o.id DESC")]
    return {
        "products": products,
        "suppliers": suppliers,
        "orders": orders,
        "summary": {
            "Products": len(products),
            "Suppliers": len(suppliers),
            "Stock value (Rs)": round(sum(p["stock"] * p["price"] for p in products)),
            "Need reorder": sum(p["status"] == "Reorder" for p in products),
            "Open orders": sum(o["status"] != "Delivered" for o in orders),
        },
    }


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, content_type="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/dashboard":
            conn = database.connect()
            try:
                self.reply(200, dashboard(conn))
            finally:
                conn.close()
        elif self.path in FILES:
            name, content_type = FILES[self.path]
            self.reply(200, (STATIC / name).read_bytes(), content_type)
        else:
            self.reply(404, {"error": "Not found"})

    def do_POST(self):
        action = services.ACTIONS.get(self.path)
        if not action:
            return self.reply(404, {"error": "Not found"})
        # requiring JSON stops other websites from posting forms to this app
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.reply(415, {"error": "Send JSON"})
        conn = database.connect()
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 10_000:
                raise ValueError("Invalid request size")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Invalid data")
            with conn:  # commit on success, roll back on error
                action(conn, data)
            self.reply(200, {"ok": True})
        except (ValueError, sqlite3.Error, OverflowError) as err:
            self.reply(400, {"error": str(err)})
        finally:
            conn.close()


if __name__ == "__main__":
    database.init_db()
    print(f"Open http://127.0.0.1:{PORT}  (press Ctrl+C to stop)")
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
