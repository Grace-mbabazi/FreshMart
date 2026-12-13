
import os
import uuid

from datetime import datetime, date
from decimal import Decimal, InvalidOperation

from flask import (
    Flask, render_template, render_template_string,
    request, redirect, url_for, flash, jsonify, session
)

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, text


# =========================
# APPLICATION CONFIGURATION
# =========================

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY", "freshmart-development-key"
)

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "postgresql://freshmart:freshmart123@localhost:5432/freshmart"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# =========================
# DATABASE MODELS
# =========================

class Branch(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    is_main = db.Column(db.Boolean, default=False, nullable=False)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    branch_id = db.Column(
        db.Integer, db.ForeignKey("branch.id"), nullable=True
    )

    name = db.Column(db.String(120), nullable=False)
    sku = db.Column(db.String(40), unique=True, nullable=False)
    category = db.Column(db.String(80))
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, default=0)
    unit = db.Column(db.String(20), default="pcs")

    branch = db.relationship("Branch")


class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    branch_id = db.Column(
        db.Integer, db.ForeignKey("branch.id"), nullable=True
    )

    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40))
    email = db.Column(db.String(120))
    points = db.Column(db.Integer, default=0)

    branch = db.relationship("Branch")


class Supplier(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    branch_id = db.Column(
        db.Integer, db.ForeignKey("branch.id"), nullable=True
    )

    name = db.Column(db.String(120), nullable=False)
    contact = db.Column(db.String(80))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(40))

    branch = db.relationship("Branch")


class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    branch_id = db.Column(
        db.Integer, db.ForeignKey("branch.id"), nullable=True
    )

    customer_id = db.Column(
        db.Integer, db.ForeignKey("customer.id")
    )

    total = db.Column(db.Numeric(10, 2), nullable=False)

    payment_method = db.Column(
        db.String(30), nullable=False, default="Cash"
    )

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow
    )

    customer = db.relationship("Customer")
    branch = db.relationship("Branch")


class SaleItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    sale_id = db.Column(
        db.Integer, db.ForeignKey("sale.id"), nullable=False
    )

    product_id = db.Column(
        db.Integer, db.ForeignKey("product.id"), nullable=False
    )

    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)

    product = db.relationship("Product")


# =========================
# BRANCH HELPERS
# =========================

def get_selected_branch():

    branch_id = session.get("branch_id")

    if not branch_id:
        return None

    return db.session.get(Branch, branch_id)


def selected_branch_id():
    return session.get("branch_id")


# Only records assigned to the selected branch are visible.
# Unassigned records remain safely stored in the database.

def visible_in_current_branch(model):

    branch_id = selected_branch_id()

    if branch_id is None:
        return model.id == -1

    return model.branch_id == branch_id


def record_belongs_to_current_branch(record):

    return (
        record is not None
        and record.branch_id is not None
        and record.branch_id == selected_branch_id()
    )


@app.context_processor
def inject_branch_information():

    return {
        "branches": Branch.query.order_by(
            Branch.is_main.desc(), Branch.name
        ).all(),

        "selected_branch": get_selected_branch()
    }


# =========================
# BRANCH SKU GENERATOR
# =========================

def generate_branch_sku(branch_id):

    branch = db.session.get(Branch, branch_id)

    if branch is None:
        raise ValueError("Selected branch was not found.")

    branch_prefixes = {
        "Kibagabaga": "KBG",
        "Kimironko": "KMR",
        "Nyarytara": "NYR"
    }

    prefix = branch_prefixes.get(branch.name)

    if prefix is None:

        prefix = "".join(
            word[0].upper()
            for word in branch.name.split()
            if word
        )[:3]

        prefix = prefix or "BRN"

    return prefix


# =========================
# BRANCH SELECTION
# =========================

@app.route("/select-branch", methods=["GET", "POST"])
def select_branch():

    if request.method == "POST":

        branch_id = request.form.get("branch_id", type=int)

        branch = db.session.get(Branch, branch_id)

        if branch is None:
            flash("Please select a valid branch.", "danger")
            return redirect(url_for("select_branch"))

        session["branch_id"] = branch.id

        flash(
            f"{branch.name} selected successfully!",
            "success"
        )

        return redirect(url_for("dashboard"))

    branch_list = Branch.query.order_by(
        Branch.is_main.desc(), Branch.name
    ).all()

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Select Branch | FreshMart</title>
        <style>
            * { box-sizing: border-box; }
            body {
                margin: 0;
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
                background: #f4f7f5;
                font-family: Arial, sans-serif;
                color: #24352c;
            }
            .container {
                width: 100%;
                max-width: 460px;
                padding: 35px;
                background: white;
                border-radius: 14px;
                box-shadow: 0 8px 30px rgba(0,0,0,.08);
            }
            .logo {
                color: #18834b;
                font-size: 25px;
                font-weight: bold;
                margin-bottom: 10px;
            }
            h1 { font-size: 24px; margin-bottom: 8px; }
            p { color: #718078; line-height: 1.5; }
            select {
                width: 100%;
                padding: 14px;
                margin: 18px 0;
                border: 1px solid #dce5df;
                border-radius: 8px;
                font-size: 15px;
                background: white;
            }
            button {
                width: 100%;
                padding: 14px;
                border: none;
                border-radius: 8px;
                background: #18834b;
                color: white;
                font-size: 15px;
                font-weight: bold;
                cursor: pointer;
            }
            button:hover { background: #116a3c; }
            .message {
                color: #b42318;
                margin-bottom: 12px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="logo">FreshMart</div>
            <h1>Select Your Branch</h1>
            <p>Please select the branch you are working in before
            accessing the system.</p>

            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="message">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <form method="POST">
                <select name="branch_id" required>
                    <option value="">Choose a branch</option>
                    {% for branch in branch_list %}
                        <option value="{{ branch.id }}">
                            {{ branch.name }}
                            {% if branch.is_main %}(Main Branch){% endif %}
                        </option>
                    {% endfor %}
                </select>

                <button type="submit">Continue to FreshMart</button>
            </form>
        </div>
    </body>
    </html>
    """, branch_list=branch_list)


@app.route("/change-branch", methods=["POST"])
def change_branch():

    session.pop("branch_id", None)

    return redirect(url_for("select_branch"))


# =========================
# REQUIRE BRANCH SELECTION
# =========================

@app.before_request
def require_branch_selection():

    allowed_endpoints = [
        "select_branch",
        "health",
        "static"
    ]

    if request.endpoint in allowed_endpoints:
        return None

    branch = get_selected_branch()

    if branch is None:
        session.pop("branch_id", None)
        flash("Please select a branch first.", "warning")
        return redirect(url_for("select_branch"))

    return None


# =========================
# DATABASE MIGRATION
# =========================

def migrate_database():

    migrations = [
        ("product", "branch_id"),
        ("customer", "branch_id"),
        ("supplier", "branch_id"),
        ("sale", "branch_id")
    ]

    for table_name, column_name in migrations:

        db.session.execute(text(f"""
            ALTER TABLE {table_name}
            ADD COLUMN IF NOT EXISTS {column_name} INTEGER
        """))

    db.session.execute(text("""
        ALTER TABLE branch
        ADD COLUMN IF NOT EXISTS is_main
        BOOLEAN NOT NULL DEFAULT FALSE
    """))

    db.session.execute(text("""
        ALTER TABLE sale
        ADD COLUMN IF NOT EXISTS payment_method
        VARCHAR(30) NOT NULL DEFAULT 'Cash'
    """))

    db.session.commit()


# =========================
# CREATE DEFAULT BRANCHES
# =========================

def seed_branches():

    branch_data = [
        ("Kibagabaga", True),
        ("Kimironko", False),
        ("Nyarytara", False)
    ]

    for branch_name, is_main in branch_data:

        branch = Branch.query.filter_by(
            name=branch_name
        ).first()

        if branch is None:
            db.session.add(
                Branch(
                    name=branch_name,
                    is_main=is_main
                )
            )

    db.session.flush()

    kibagabaga = Branch.query.filter_by(
        name="Kibagabaga"
    ).first()

    if kibagabaga:
        kibagabaga.is_main = True

    other_branches = Branch.query.filter(
        Branch.name.in_(["Kimironko", "Nyarytara"])
    ).all()

    for branch in other_branches:
        branch.is_main = False

    db.session.commit()


# =========================
# SAMPLE DATA
# =========================

def seed_data():

    # Sample records intentionally remain unassigned.
    if Product.query.count() == 0:

        products = [
            Product(
                name="Fresh Tomatoes",
                sku="FM-1001",
                category="Vegetables",
                price=1200,
                stock=85,
                unit="kg"
            ),
            Product(
                name="Organic Bananas",
                sku="FM-1002",
                category="Fruits",
                price=1800,
                stock=46,
                unit="kg"
            ),
            Product(
                name="Whole Milk 1L",
                sku="FM-1003",
                category="Dairy",
                price=1500,
                stock=32,
                unit="bottle"
            ),
            Product(
                name="Premium Rice 5kg",
                sku="FM-1004",
                category="Grains",
                price=8500,
                stock=18,
                unit="bag"
            ),
            Product(
                name="Cooking Oil 1L",
                sku="FM-1005",
                category="Household",
                price=3200,
                stock=7,
                unit="bottle"
            )
        ]

        db.session.add_all(products)

    if Customer.query.count() == 0:

        db.session.add_all([
            Customer(
                name="Grace Uwase",
                phone="0788000101",
                email="grace@example.com",
                points=120
            ),
            Customer(
                name="Eric Niyonzima",
                phone="0788000102",
                email="eric@example.com",
                points=85
            )
        ])

    if Supplier.query.count() == 0:

        db.session.add_all([
            Supplier(
                name="Kigali Fresh Produce",
                contact="Jean",
                phone="0788111222",
                email="orders@example.com"
            ),
            Supplier(
                name="Rwanda Dairy Co.",
                contact="Diane",
                phone="0788333444",
                email="sales@example.com"
            )
        ])

    db.session.commit()


# =========================
# DASHBOARD
# =========================

@app.route("/")
def dashboard():

    product_count = Product.query.filter(
        visible_in_current_branch(Product)
    ).count()

    customer_count = Customer.query.filter(
        visible_in_current_branch(Customer)
    ).count()

    low_stock = Product.query.filter(
        visible_in_current_branch(Product),
        Product.stock <= 10
    ).count()

    today_start = datetime.combine(
        date.today(), datetime.min.time()
    )

    today_sales = db.session.query(
        func.coalesce(func.sum(Sale.total), 0)
    ).filter(
        visible_in_current_branch(Sale),
        Sale.created_at >= today_start
    ).scalar()

    recent_sales = Sale.query.filter(
        visible_in_current_branch(Sale)
    ).order_by(
        Sale.created_at.desc()
    ).limit(5).all()

    low_products = Product.query.filter(
        visible_in_current_branch(Product)
    ).order_by(
        Product.stock.asc()
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        product_count=product_count,
        customer_count=customer_count,
        low_stock=low_stock,
        today_sales=today_sales,
        recent_sales=recent_sales,
        low_products=low_products
    )


# =========================
# INVENTORY
# =========================

@app.route("/products", methods=["GET", "POST"])
def products():

    branch_id = selected_branch_id()

    if request.method == "POST":

        try:
            name = request.form.get("name", "").strip()
            category = request.form.get("category", "").strip()

            price = Decimal(request.form.get("price", ""))
            stock = int(request.form.get("stock", ""))

            unit = request.form.get(
                "unit", "pcs"
            ).strip() or "pcs"

            if not name:
                raise ValueError("Product name is required.")

            if price < 0 or stock < 0:
                raise ValueError(
                    "Price and stock cannot be negative."
                )

            prefix = generate_branch_sku(branch_id)

            # Temporary unique SKU before generating the final SKU.
            temporary_sku = f"TEMP-{uuid.uuid4().hex}"

            product = Product(
                branch_id=branch_id,
                name=name,
                sku=temporary_sku,
                category=category,
                price=price,
                stock=stock,
                unit=unit
            )

            db.session.add(product)

            # Get the globally unique database ID.
            db.session.flush()

            # Generate the final branch-specific SKU.
            product.sku = f"{prefix}-{product.id:06d}"

            db.session.commit()

            flash(
                f"Product added successfully! Generated SKU: {product.sku}",
                "success"
            )

        except (ValueError, InvalidOperation) as error:

            db.session.rollback()

            print("PRODUCT VALIDATION ERROR:", error)

            flash(str(error), "danger")

        except Exception as error:

            db.session.rollback()

            print("PRODUCT ERROR:", error)

            flash(
                "Unable to add product. Please check the product details.",
                "danger"
            )

        return redirect(url_for("products"))

    all_products = Product.query.filter(
        visible_in_current_branch(Product)
    ).order_by(Product.name).all()

    return render_template(
        "products.html",
        products=all_products
    )


@app.route("/products/<int:product_id>/delete", methods=["POST"])
def delete_product(product_id):

    product = Product.query.filter(
        Product.id == product_id,
        visible_in_current_branch(Product)
    ).first()

    if product is None:
        flash("Product not found.", "danger")
        return redirect(url_for("products"))

    try:
        db.session.delete(product)
        db.session.commit()

        flash("Product deleted successfully!", "success")

    except Exception as error:
        db.session.rollback()
        print("PRODUCT DELETE ERROR:", error)
        flash("Unable to delete this product.", "danger")

    return redirect(url_for("products"))


# =========================
# POINT OF SALE
# =========================

@app.route("/pos")
def pos():

    available_products = Product.query.filter(
        visible_in_current_branch(Product),
        Product.stock > 0
    ).order_by(Product.name).all()

    all_customers = Customer.query.filter(
        visible_in_current_branch(Customer)
    ).order_by(Customer.name).all()

    return render_template(
        "pos.html",
        products=available_products,
        customers=all_customers
    )


# =========================
# REGISTER CUSTOMER FROM POS
# =========================

@app.post("/api/customers")
def create_pos_customer():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    email = str(data.get("email", "")).strip()

    if not name:
        return jsonify(
            error="Customer name is required."
        ), 400

    try:
        customer = Customer(
            branch_id=selected_branch_id(),
            name=name,
            phone=phone,
            email=email
        )

        db.session.add(customer)
        db.session.commit()

        return jsonify(
            message="Customer registered successfully.",
            customer_id=customer.id,
            customer_name=customer.name
        ), 201

    except Exception as error:
        db.session.rollback()
        print("POS CUSTOMER ERROR:", error)

        return jsonify(
            error="Unable to register customer."
        ), 400


# =========================
# COMPLETE POS SALE
# =========================

@app.post("/api/sales")
def create_sale():

    data = request.get_json(silent=True) or {}

    branch_id = selected_branch_id()
    items = data.get("items", [])

    payment_method = str(
        data.get("payment_method", "")
    ).strip()

    customer_id = data.get("customer_id") or None

    allowed_payment_methods = [
        "MoMo", "Cash", "Card", "Cheque"
    ]

    if not isinstance(items, list) or not items:
        return jsonify(error="Your cart is empty."), 400

    if payment_method not in allowed_payment_methods:
        return jsonify(
            error="Please select a valid payment method."
        ), 400

    try:

        customer = None

        if customer_id is not None:

            customer_id = int(customer_id)

            customer = Customer.query.filter(
                Customer.id == customer_id,
                visible_in_current_branch(Customer)
            ).first()

            if customer is None:
                return jsonify(
                    error="Selected customer was not found in this branch."
                ), 400

        quantities = {}

        for item in items:

            product_id = int(item["product_id"])
            quantity = int(item["quantity"])

            if quantity < 1:
                raise ValueError(
                    "Product quantity must be at least 1."
                )

            quantities[product_id] = (
                quantities.get(product_id, 0) + quantity
            )

        total = Decimal("0.00")
        validated_items = []

        for product_id, quantity in quantities.items():

            product = db.session.execute(
                db.select(Product)
                .where(
                    Product.id == product_id,
                    visible_in_current_branch(Product)
                )
                .with_for_update()
            ).scalar_one_or_none()

            if product is None:
                raise ValueError(
                    "A selected product was not found in this branch."
                )

            if product.stock < quantity:
                raise ValueError(
                    f"Not enough stock for {product.name}. "
                    f"Available: {product.stock} {product.unit}."
                )

            unit_price = Decimal(str(product.price))
            total += unit_price * quantity

            validated_items.append({
                "product": product,
                "quantity": quantity,
                "unit_price": unit_price
            })

        sale = Sale(
            branch_id=branch_id,
            customer_id=customer_id,
            total=total,
            payment_method=payment_method
        )

        db.session.add(sale)
        db.session.flush()

        for item in validated_items:

            product = item["product"]
            quantity = item["quantity"]

            product.stock -= quantity

            db.session.add(
                SaleItem(
                    sale_id=sale.id,
                    product_id=product.id,
                    quantity=quantity,
                    unit_price=item["unit_price"]
                )
            )

        if customer:
            customer.points = (
                (customer.points or 0) + int(total // 1000)
            )

        db.session.commit()

        return jsonify(
            message="Sale completed successfully!",
            sale_id=sale.id,
            total=str(total),
            payment_method=payment_method
        ), 201

    except (
        ValueError, TypeError, KeyError, InvalidOperation
    ) as error:

        db.session.rollback()
        return jsonify(error=str(error)), 400

    except Exception as error:

        db.session.rollback()
        print("SALE ERROR:", error)

        return jsonify(
            error="The sale could not be completed. Please try again."
        ), 500


# =========================
# CUSTOMERS
# =========================

@app.route("/customers", methods=["GET", "POST"])
def customers():

    branch_id = selected_branch_id()

    if request.method == "POST":

        name = request.form.get("name", "").strip()

        if not name:
            flash("Customer name is required.", "danger")
            return redirect(url_for("customers"))

        try:
            customer = Customer(
                branch_id=branch_id,
                name=name,
                phone=request.form.get("phone", "").strip(),
                email=request.form.get("email", "").strip()
            )

            db.session.add(customer)
            db.session.commit()

            flash("Customer added successfully!", "success")

        except Exception as error:
            db.session.rollback()
            print("CUSTOMER ADD ERROR:", error)
            flash("Unable to add customer.", "danger")

        return redirect(url_for("customers"))

    all_customers = Customer.query.filter(
        visible_in_current_branch(Customer)
    ).order_by(Customer.id.desc()).all()

    return render_template(
        "customers.html",
        customers=all_customers
    )


# =========================
# EDIT CUSTOMER
# =========================

@app.route(
    "/customers/edit/<int:customer_id>",
    methods=["GET", "POST"]
)
def edit_customer(customer_id):

    customer = Customer.query.filter(
        Customer.id == customer_id,
        visible_in_current_branch(Customer)
    ).first()

    if customer is None:
        flash("Customer not found.", "danger")
        return redirect(url_for("customers"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()

        if not name:
            flash("Customer name is required.", "danger")
            return render_template(
                "edit_customer.html",
                customer=customer
            )

        try:
            customer.name = name
            customer.phone = request.form.get(
                "phone", ""
            ).strip()
            customer.email = request.form.get(
                "email", ""
            ).strip()

            db.session.commit()

            flash("Customer updated successfully!", "success")
            return redirect(url_for("customers"))

        except Exception as error:
            db.session.rollback()
            print("CUSTOMER UPDATE ERROR:", error)
            flash("Unable to update customer.", "danger")

    return render_template(
        "edit_customer.html",
        customer=customer
    )


# =========================
# DELETE CUSTOMER
# =========================

@app.route(
    "/customers/delete/<int:customer_id>",
    methods=["POST"]
)
def delete_customer(customer_id):

    customer = Customer.query.filter(
        Customer.id == customer_id,
        visible_in_current_branch(Customer)
    ).first()

    if customer is None:
        flash("Customer not found.", "danger")
        return redirect(url_for("customers"))

    try:
        db.session.delete(customer)
        db.session.commit()

        flash("Customer deleted successfully!", "success")

    except Exception as error:
        db.session.rollback()
        print("CUSTOMER DELETE ERROR:", error)
        flash(
            "Unable to delete customer. This customer may have sales records.",
            "danger"
        )

    return redirect(url_for("customers"))


# =========================
# SUPPLIERS
# =========================

@app.route("/suppliers", methods=["GET", "POST"])
def suppliers():

    branch_id = selected_branch_id()

    if request.method == "POST":

        try:
            name = request.form.get("name", "").strip()

            if not name:
                flash("Supplier name is required.", "danger")
                return redirect(url_for("suppliers"))

            supplier = Supplier(
                branch_id=branch_id,
                name=name,
                contact=request.form.get("contact", "").strip(),
                phone=request.form.get("phone", "").strip(),
                email=request.form.get("email", "").strip()
            )

            db.session.add(supplier)
            db.session.commit()

            flash("Supplier added successfully!", "success")

        except Exception as error:
            db.session.rollback()
            print("SUPPLIER ADD ERROR:", error)
            flash("Unable to add supplier.", "danger")

        return redirect(url_for("suppliers"))

    all_suppliers = Supplier.query.filter(
        visible_in_current_branch(Supplier)
    ).order_by(Supplier.id.desc()).all()

    return render_template(
        "suppliers.html",
        suppliers=all_suppliers
    )


# =========================
# EDIT SUPPLIER
# =========================

@app.route(
    "/suppliers/edit/<int:supplier_id>",
    methods=["GET", "POST"]
)
def edit_supplier(supplier_id):

    supplier = Supplier.query.filter(
        Supplier.id == supplier_id,
        visible_in_current_branch(Supplier)
    ).first()

    if supplier is None:
        flash("Supplier not found.", "danger")
        return redirect(url_for("suppliers"))

    if request.method == "POST":

        try:
            name = request.form.get("name", "").strip()

            if not name:
                flash("Supplier name is required.", "danger")
                return render_template(
                    "edit_supplier.html",
                    supplier=supplier
                )

            supplier.name = name
            supplier.contact = request.form.get(
                "contact", ""
            ).strip()
            supplier.phone = request.form.get(
                "phone", ""
            ).strip()
            supplier.email = request.form.get(
                "email", ""
            ).strip()

            db.session.commit()

            flash("Supplier updated successfully!", "success")
            return redirect(url_for("suppliers"))

        except Exception as error:
            db.session.rollback()
            print("SUPPLIER UPDATE ERROR:", error)
            flash("Unable to update supplier.", "danger")

    return render_template(
        "edit_supplier.html",
        supplier=supplier
    )


# =========================
# DELETE SUPPLIER
# =========================

@app.route(
    "/suppliers/delete/<int:supplier_id>",
    methods=["POST"]
)
def delete_supplier(supplier_id):

    supplier = Supplier.query.filter(
        Supplier.id == supplier_id,
        visible_in_current_branch(Supplier)
    ).first()

    if supplier is None:
        flash("Supplier not found.", "danger")
        return redirect(url_for("suppliers"))

    try:
        db.session.delete(supplier)
        db.session.commit()

        flash("Supplier deleted successfully!", "success")

    except Exception as error:
        db.session.rollback()
        print("SUPPLIER DELETE ERROR:", error)
        flash("Unable to delete supplier.", "danger")

    return redirect(url_for("suppliers"))


# =========================
# SALES REPORTS
# =========================

@app.route("/reports")
def reports():

    sales = Sale.query.filter(
        visible_in_current_branch(Sale)
    ).order_by(
        Sale.created_at.desc()
    ).limit(100).all()

    total_revenue = db.session.query(
        func.coalesce(func.sum(Sale.total), 0)
    ).filter(
        visible_in_current_branch(Sale)
    ).scalar()

    return render_template(
        "reports.html",
        sales=sales,
        total_revenue=total_revenue
    )


# =========================
# HEALTH CHECK
# =========================

@app.route("/health")
def health():

    db.session.execute(text("SELECT 1"))

    return jsonify(
        status="healthy",
        service="FreshMart API"
    )


# =========================
# INITIALIZE DATABASE
# =========================

with app.app_context():

    db.create_all()

    migrate_database()

    seed_branches()

    seed_data()


# =========================
# RUN APPLICATION
# =========================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
