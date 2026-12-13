"""Cloud-ready REST API (stdlib only). Reads PORT from the environment like Cloud Run / Heroku."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import date
from urllib.parse import urlparse

import ai
from db import conn, init_db


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        with conn() as c:
            if parts == ["health"]:
                return self._send(200, {"status": "ok"})
            if parts == ["products"]:
                return self._send(200, [dict(r) for r in c.execute("SELECT * FROM products")])
        if len(parts) == 2 and parts[0] == "forecast":
            return self._send(200, {"sku": parts[1], "next_7_days": ai.forecast(parts[1])})
        if len(parts) == 2 and parts[0] == "recommend":
            return self._send(200, {"sku": parts[1], "also_bought": ai.recommend(parts[1])})
        if parts == ["restock"]:
            return self._send(200, ai.restock_plan())
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if urlparse(self.path).path != "/orders":
            return self._send(404, {"error": "not found"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            items = body["items"]          # [{"sku": "milk", "qty": 2}, ...]
        except (ValueError, KeyError):
            return self._send(400, {"error": 'expected {"items":[{"sku":..,"qty":..}]}'})
        with conn() as c:
            total = 0.0
            for it in items:                # check stock first
                row = c.execute("SELECT price, stock FROM products WHERE sku=?", (it["sku"],)).fetchone()
                if not row or row["stock"] < it["qty"]:
                    return self._send(409, {"error": f"unavailable: {it['sku']}"})
                total += row["price"] * it["qty"]
            oid = c.execute("INSERT INTO orders(day) VALUES(?)", (date.today().isoformat(),)).lastrowid
            for it in items:
                c.execute("INSERT INTO order_items VALUES(?,?,?)", (oid, it["sku"], it["qty"]))
                c.execute("UPDATE products SET stock=stock-? WHERE sku=?", (it["qty"], it["sku"]))
        self._send(201, {"order_id": oid, "total": round(total, 2)})


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 8080))
    print(f"Retail API listening on :{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
