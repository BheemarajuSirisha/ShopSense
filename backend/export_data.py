import os
import sys
import csv
from datetime import datetime

# Configure UTF-8 encoding for Windows stdout/stderr
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from dotenv import load_dotenv
from sqlalchemy.orm import Session
from sqlalchemy import select

backend_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(backend_dir, ".env"))
load_dotenv()

from app.database import SessionLocal
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.vendor import Vendor
from app.models.customer import Customer
from app.models.transaction import Transaction
from app.models.customer_interaction import CustomerInteraction


def export_all_datasets():
    data_dir = os.path.join(backend_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    db: Session = SessionLocal()

    try:
        print(f"📁 Exporting development datasets from PostgreSQL to {data_dir}...")

        # 1. products.csv
        products = db.execute(select(Product)).scalars().all()
        products_file = os.path.join(data_dir, "products.csv")
        with open(products_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["product_id", "product_name", "category", "subcategory", "price", "cost_price", "stock", "availability", "status", "vendor_id", "is_synthetic"])
            for p in products:
                writer.writerow([p.product_id, p.product_name, p.category, p.subcategory, p.price, p.cost_price, p.stock, p.availability, p.status, p.vendor_id, p.is_synthetic])
        print(f"   ✓ products.csv ({len(products)} rows)")

        # 2. inventory.csv
        inventories = db.execute(select(Inventory)).scalars().all()
        inv_file = os.path.join(data_dir, "inventory.csv")
        with open(inv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["inventory_id", "product_id", "current_stock", "warehouse", "reorder_level", "last_updated", "is_synthetic"])
            for inv in inventories:
                writer.writerow([inv.inventory_id, inv.product_id, inv.current_stock, inv.warehouse, inv.reorder_level, inv.last_updated, inv.is_synthetic])
        print(f"   ✓ inventory.csv ({len(inventories)} rows)")

        # 3. customers.csv
        customers = db.execute(select(Customer)).scalars().all()
        cust_file = os.path.join(data_dir, "customers.csv")
        with open(cust_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["customer_id", "name", "email", "phone", "city", "state", "customer_segment", "created_at", "is_synthetic"])
            for c in customers:
                writer.writerow([c.customer_id, c.name, c.email, c.phone, c.city, c.state, c.customer_segment, c.created_at, c.is_synthetic])
        print(f"   ✓ customers.csv ({len(customers)} rows)")

        # 4. transactions.csv & sales_history.csv
        transactions = db.execute(select(Transaction).order_by(Transaction.transaction_date.asc())).scalars().all()
        txn_file = os.path.join(data_dir, "transactions.csv")
        with open(txn_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["transaction_id", "product_id", "vendor_id", "customer_id", "quantity", "amount", "status", "transaction_date", "is_synthetic"])
            for t in transactions:
                writer.writerow([t.transaction_id, t.product_id, t.vendor_id, t.customer_id, t.quantity, t.amount, t.status, t.transaction_date, t.is_synthetic])
        print(f"   ✓ transactions.csv ({len(transactions)} rows)")

        # sales_history.csv (joined with product metadata)
        sales_hist_file = os.path.join(data_dir, "sales_history.csv")
        prod_map = {p.product_id: p for p in products}
        with open(sales_hist_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "product_id", "product_name", "category", "vendor_id", "units_sold", "revenue", "status"])
            for t in transactions:
                p = prod_map.get(t.product_id)
                p_name = p.product_name if p else ""
                cat = p.category if p else ""
                writer.writerow([t.transaction_date.strftime("%Y-%m-%d"), t.product_id, p_name, cat, t.vendor_id, t.quantity, t.amount, t.status])
        print(f"   ✓ sales_history.csv ({len(transactions)} rows)")

        # 5. recommendation_interactions.csv
        interactions = db.execute(select(CustomerInteraction).order_by(CustomerInteraction.timestamp.asc())).scalars().all()
        interact_file = os.path.join(data_dir, "recommendation_interactions.csv")
        with open(interact_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["interaction_id", "customer_id", "product_id", "interaction_type", "rating", "weight", "timestamp", "is_synthetic"])
            for it in interactions:
                writer.writerow([it.interaction_id, it.customer_id, it.product_id, it.interaction_type, it.rating, it.weight, it.timestamp, it.is_synthetic])
        print(f"   ✓ recommendation_interactions.csv ({len(interactions)} rows)")

        print("🎉 All 6 development CSV datasets successfully exported to backend/data/!\n")

    finally:
        db.close()


if __name__ == "__main__":
    export_all_datasets()
