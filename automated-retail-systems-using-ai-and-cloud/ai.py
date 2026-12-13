"""AI components (pure Python, no external libraries).

1. Demand forecasting: least-squares linear trend over daily sales.
2. Recommendations: item-to-item co-occurrence ("bought together").
3. Auto-restock: compare forecast demand with stock and suggest reorder quantity.
"""
from collections import Counter, defaultdict
from itertools import combinations

from db import conn


def daily_sales(sku: str) -> list[int]:
    with conn() as c:
        rows = c.execute("""SELECT o.day, SUM(i.qty) q FROM order_items i JOIN orders o
                            ON o.id=i.order_id WHERE i.sku=? GROUP BY o.day ORDER BY o.day""",
                         (sku,)).fetchall()
    return [r["q"] for r in rows]


def forecast(sku: str, horizon: int = 7) -> list[float]:
    y = daily_sales(sku)
    n = len(y)
    if n < 2:
        return [float(y[0]) if y else 0.0] * horizon
    xm, ym = (n - 1) / 2, sum(y) / n
    slope = sum((x - xm) * (v - ym) for x, v in enumerate(y)) / sum((x - xm) ** 2 for x in range(n))
    icpt = ym - slope * xm
    return [max(0.0, round(icpt + slope * (n + h), 1)) for h in range(horizon)]


def recommend(sku: str, k: int = 3) -> list[dict]:
    with conn() as c:
        rows = c.execute("SELECT order_id, sku FROM order_items").fetchall()
    baskets = defaultdict(set)
    for r in rows:
        baskets[r["order_id"]].add(r["sku"])
    pair = Counter()
    for b in baskets.values():
        for a, b2 in combinations(sorted(b), 2):
            pair[(a, b2)] += 1
    scores = Counter()
    for (a, b), n in pair.items():
        if a == sku:
            scores[b] += n
        elif b == sku:
            scores[a] += n
    return [{"sku": s, "score": n} for s, n in scores.most_common(k)]


def restock_plan(horizon: int = 7, safety: float = 1.2) -> list[dict]:
    plan = []
    with conn() as c:
        products = c.execute("SELECT sku, stock FROM products").fetchall()
    for p in products:
        need = sum(forecast(p["sku"], horizon)) * safety
        if need > p["stock"]:
            plan.append({"sku": p["sku"], "stock": p["stock"],
                         "forecast_demand": round(need, 1),
                         "order_qty": int(need - p["stock"]) + 1})
    return plan
