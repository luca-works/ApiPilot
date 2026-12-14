# @Author : luca
from flask import Flask, request

PRODUCTS = {1: "Notebook", 2: "Pen", 3: "Pencil"}


def create_app():
    app = Flask(__name__)
    cart = {}
    orders = {}

    @app.before_request
    def authenticate():
        if request.path.startswith(("/me", "/cart", "/orders")):
            if request.headers.get("Authorization") != "Bearer demo-only":
                return {"error": "unauthorized"}, 401

    @app.post("/login")
    def login():
        if request.json == {"name": "demo", "pin": "0000"}:
            return {"token": "demo-only"}
        return {"error": "invalid login"}, 401

    @app.get("/me")
    def profile():
        return {"name": "demo"}

    @app.get("/products")
    def products():
        query = request.args.get("q", "").lower()
        page = request.args.get("page", "1")
        if not page.isdecimal() or len(page) > 6 or int(page) < 1:
            return {"error": "invalid page"}, 400
        start = (int(page) - 1) * 2
        items = [dict(id=i, name=n) for i, n in PRODUCTS.items() if query in n.lower()]
        return {"items": items[start:start + 2]}

    @app.get("/products/<int:item>")
    def product(item):
        if item not in PRODUCTS:
            return {"error": "unknown product"}, 404
        return {"id": item, "name": PRODUCTS[item]}

    @app.route("/cart/<int:item>", methods=["PUT", "DELETE"])
    def update(item):
        if item not in PRODUCTS:
            return {"error": "unknown product"}, 404
        if request.method == "DELETE":
            cart.pop(item, None)
        else:
            qty = request.json.get("qty") if isinstance(request.json, dict) else None
            if type(qty) is not int or qty < 1:
                return {"error": "invalid quantity"}, 400
            cart[item] = qty
        return {"count": sum(cart.values())}

    @app.post("/orders")
    def checkout():
        if not cart:
            return {"error": "empty cart"}, 409
        key = len(orders) + 1
        orders[key] = dict(id=key, count=sum(cart.values()), state="created")
        cart.clear()
        return orders[key], 201

    @app.route("/orders/<int:key>", methods=["GET", "DELETE"])
    def order(key):
        if key not in orders:
            return {"error": "unknown order"}, 404
        if request.method == "DELETE":
            orders[key]["state"] = "cancelled"
        return orders[key]

    return app
