import os
import sys
import random
from datetime import datetime, timedelta, timezone

# Configure UTF-8 encoding for Windows stdout/stderr
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from dotenv import load_dotenv
from sqlalchemy.orm import Session
from sqlalchemy import select, func, text

# Load backend environment
backend_dir = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(backend_dir, ".env"))
load_dotenv()

from app.database import SessionLocal, engine
from app.models.vendor import Vendor
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.transaction import Transaction
from app.models.warehouse import Warehouse
from app.models.inventory_movement import InventoryMovement
from app.models.customer import Customer
from app.models.customer_interaction import CustomerInteraction

# Set seed for reproducible development data
random.seed(42)

WAREHOUSES_DATA = [
    {"name": "Central Hub Warehouse", "location": "Dallas, TX", "capacity": 50000},
    {"name": "East Coast Logistics Center", "location": "Newark, NJ", "capacity": 35000},
    {"name": "West Coast Fulfillment Center", "location": "Oakland, CA", "capacity": 40000},
    {"name": "Midwest Distribution Hub", "location": "Chicago, IL", "capacity": 30000},
]

FIRST_NAMES = [
    "Aarav", "Aditi", "Alexander", "Amara", "Benjamin", "Chloe", "Daniel", "Elena",
    "Fatima", "Gabriel", "Hannah", "Ishaan", "Jessica", "Kavya", "Liam", "Maya",
    "Noah", "Olivia", "Priya", "Quinn", "Rohan", "Sophia", "Tara", "Umar",
    "Valentina", "William", "Xavier", "Yasmin", "Zachary", "Ananya", "Lucas", "Mei"
]

LAST_NAMES = [
    "Sharma", "Patel", "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia",
    "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
    "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee",
    "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis"
]

CITIES_STATES = [
    ("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"), ("Houston", "TX"),
    ("Phoenix", "AZ"), ("Philadelphia", "PA"), ("San Antonio", "TX"), ("San Diego", "CA"),
    ("Dallas", "TX"), ("Austin", "TX"), ("San Jose", "CA"), ("Seattle", "WA"),
    ("Denver", "CO"), ("Boston", "MA"), ("Atlanta", "GA"), ("Miami", "FL"),
    ("Portland", "OR"), ("Minneapolis", "MN"), ("Charlotte", "NC"), ("Nashville", "TN")
]


def seed_warehouses(db: Session):
    created_count = 0
    for w in WAREHOUSES_DATA:
        existing = db.execute(select(Warehouse).where(Warehouse.warehouse_name == w["name"])).scalar_one_or_none()
        if not existing:
            wh = Warehouse(
                warehouse_name=w["name"],
                location=w["location"],
                capacity=w["capacity"],
                is_active=True
            )
            db.add(wh)
            created_count += 1
    db.commit()
    print(f"📦 Warehouses verified/created ({created_count} new).")


def enrich_existing_products(db: Session):
    """Enriches products with subcategories, cost prices, availability, and descriptions."""
    products = db.execute(select(Product)).scalars().all()
    categories_subcategories = {
        "Jewelry & Luxury": ["Fine Rings", "Earrings", "Necklaces", "Bracelets"],
        "Jewelry": ["Fine Rings", "Earrings", "Necklaces", "Bracelets"],
        "Accessories": ["Leather Goods", "Bags", "Belts", "Wallets"],
        "Electronics": ["Audio", "Peripherals", "Cables", "Smart Home"],
        "Fashion": ["Outerwear", "Tops", "Dresses", "Activewear"],
        "Gourmet": ["Artisan Coffee", "Fine Teas", "Spices", "Chocolates"],
        "Home & Living": ["Decor", "Kitchenware", "Bedding", "Ceramics"],
    }

    updated = 0
    for p in products:
        needs_update = False
        if not p.cost_price or p.cost_price <= 0:
            p.cost_price = round(float(p.price) * 0.58, 2)
            needs_update = True
        if not p.subcategory:
            subs = categories_subcategories.get(p.category, ["General Goods", "Essentials"])
            p.subcategory = random.choice(subs)
            needs_update = True
        if not p.description:
            p.description = f"Premium {p.product_name} crafted with superior materials and design standards."
            needs_update = True
        if not p.status:
            p.status = "active"
            needs_update = True
        if not p.availability:
            p.availability = "out_of_stock" if p.stock <= 0 else ("low_stock" if p.stock <= 15 else "in_stock")
            needs_update = True
        if needs_update:
            updated += 1

    db.commit()
    print(f"💎 Products catalog verified and enriched ({updated} updated).")


def seed_customers(db: Session, target_count: int = 150):
    existing_synthetic = db.execute(
        select(func.count(Customer.customer_id)).where(Customer.is_synthetic == True)
    ).scalar() or 0

    if existing_synthetic >= target_count:
        print(f"👥 Synthetic customers already present ({existing_synthetic} found). Skipping customer creation.")
        return db.execute(select(Customer).where(Customer.is_synthetic == True)).scalars().all()

    to_create = target_count - existing_synthetic
    print(f"👥 Generating {to_create} development customers (marked is_synthetic=True)...")

    new_customers = []
    used_emails = set(
        db.execute(select(Customer.email)).scalars().all()
    )

    now = datetime.now(timezone.utc)
    for i in range(to_create):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        city, state = random.choice(CITIES_STATES)
        email = f"{first.lower()}.{last.lower()}{random.randint(10, 9999)}@devcustomer.shopsense.internal"
        while email in used_emails:
            email = f"{first.lower()}.{last.lower()}{random.randint(10000, 99999)}@devcustomer.shopsense.internal"
        used_emails.add(email)

        phone = f"+1 ({random.randint(200, 999)}) {random.randint(200, 899)}-{random.randint(1000, 9999)}"
        created_days_ago = random.randint(100, 400)
        c_date = now - timedelta(days=created_days_ago)

        cust = Customer(
            name=f"{first} {last}",
            email=email,
            phone=phone,
            city=city,
            state=state,
            customer_segment="Regular",
            created_at=c_date,
            is_synthetic=True
        )
        db.add(cust)
        new_customers.append(cust)

    db.commit()
    print(f"✅ Created {len(new_customers)} synthetic customers.")
    return db.execute(select(Customer).where(Customer.is_synthetic == True)).scalars().all()


def seed_transactions_and_interactions(db: Session, customers, target_orders: int = 1200):
    """
    Generates 12 months of realistic sales transactions with seasonal patterns:
    - Q4 holiday surge (Nov-Dec: +60% volume)
    - Q2 spring lift (Mar-Apr: +20%)
    - Weekend spikes
    Also generates customer interactions (purchases, ratings, views, cart additions).
    """
    existing_synthetic_txns = db.execute(
        select(func.count(Transaction.transaction_id)).where(Transaction.is_synthetic == True)
    ).scalar() or 0

    if existing_synthetic_txns >= 500:
        print(f"🛒 Synthetic transactions already present ({existing_synthetic_txns} found). Skipping order seeding.")
        return

    products = db.execute(select(Product)).scalars().all()
    if not products:
        print("⚠️ No products found in database. Cannot seed transactions.")
        return

    now = datetime.now(timezone.utc)
    print(f"🛒 Seeding {target_orders} seasonal transactions across 12 months for {len(customers)} customers...")

    # Assign affinities to customers (each customer prefers 1-2 categories)
    categories = list(set(p.category for p in products))
    customer_affinities = {}
    for c in customers:
        preferred = random.sample(categories, min(2, len(categories)))
        # customer spending tier: high, medium, low
        spending_tier = random.choices(["high", "medium", "low", "at_risk"], weights=[0.20, 0.45, 0.25, 0.10])[0]
        customer_affinities[c.customer_id] = {
            "categories": preferred,
            "tier": spending_tier
        }

    transactions_to_add = []
    interactions_to_add = []
    movements_to_add = []

    # Map inventory for quick lookup
    inventories = {inv.product_id: inv for inv in db.execute(select(Inventory)).scalars().all()}
    warehouses = db.execute(select(Warehouse)).scalars().all()
    warehouse_names = [w.warehouse_name for w in warehouses] if warehouses else ["Central Hub Warehouse"]

    created_txns = 0
    # Distribute orders over 365 days
    for day_offset in range(365, 0, -1):
        order_date = now - timedelta(days=day_offset, hours=random.randint(1, 23), minutes=random.randint(0, 59))
        month = order_date.month
        day_of_week = order_date.weekday()  # 5=Sat, 6=Sun

        # Base orders per day
        base_rate = 3.2
        # Seasonality multipliers
        if month in (11, 12):
            season_mult = 1.70  # Holiday shopping surge
        elif month in (3, 4):
            season_mult = 1.25  # Spring refresh lift
        elif month in (7, 8):
            season_mult = 0.85  # Summer lull
        elif month == 1:
            season_mult = 0.90  # Post-holiday dip
        else:
            season_mult = 1.05

        # Weekend spike
        dow_mult = 1.30 if day_of_week in (5, 6) else 0.95

        daily_orders = int(random.gauss(base_rate * season_mult * dow_mult, 1.2))
        daily_orders = max(1, min(daily_orders, 12))

        for _ in range(daily_orders):
            if created_txns >= target_orders:
                break

            cust = random.choice(customers)
            affinity = customer_affinities.get(cust.customer_id, {"categories": categories, "tier": "medium"})

            # At-risk customers haven't purchased in the last 120 days
            if affinity["tier"] == "at_risk" and day_offset < 120:
                continue

            # Bias product selection toward affinity categories
            if random.random() < 0.75:
                eligible_prods = [p for p in products if p.category in affinity["categories"]]
            else:
                eligible_prods = products

            if not eligible_prods:
                eligible_prods = products

            prod = random.choice(eligible_prods)

            # Quantity based on product price and tier
            if affinity["tier"] == "high":
                qty = random.choices([1, 2, 3, 4], weights=[0.4, 0.35, 0.15, 0.10])[0]
            else:
                qty = random.choices([1, 2, 3], weights=[0.75, 0.20, 0.05])[0]

            amount = round(float(prod.price) * qty, 2)
            status = "completed" if random.random() > 0.03 else "cancelled"

            txn = Transaction(
                product_id=prod.product_id,
                vendor_id=prod.vendor_id,
                customer_id=cust.customer_id,
                quantity=qty,
                amount=amount,
                status=status,
                transaction_date=order_date,
                is_synthetic=True
            )
            transactions_to_add.append(txn)
            created_txns += 1

            # Corresponding customer interactions
            if status == "completed":
                # 1. Purchase interaction (high weight)
                interactions_to_add.append(
                    CustomerInteraction(
                        customer_id=cust.customer_id,
                        product_id=prod.product_id,
                        interaction_type="purchase",
                        rating=None,
                        weight=5.0,
                        timestamp=order_date,
                        is_synthetic=True
                    )
                )

                # 2. Rating (65% of buyers leave a rating)
                if random.random() < 0.65:
                    rating_val = random.choices([5.0, 4.0, 3.0, 2.0], weights=[0.60, 0.28, 0.08, 0.04])[0]
                    interactions_to_add.append(
                        CustomerInteraction(
                            customer_id=cust.customer_id,
                            product_id=prod.product_id,
                            interaction_type="rating",
                            rating=rating_val,
                            weight=rating_val,
                            timestamp=order_date + timedelta(days=random.randint(1, 5)),
                            is_synthetic=True
                        )
                    )

                # 3. Corresponding sale movement in inventory history
                inv = inventories.get(prod.product_id)
                wh_name = inv.warehouse if (inv and inv.warehouse) else random.choice(warehouse_names)
                inv_id = inv.inventory_id if inv else 1
                movements_to_add.append(
                    InventoryMovement(
                        inventory_id=inv_id,
                        product_id=prod.product_id,
                        movement_type="sale",
                        quantity=qty,
                        warehouse=wh_name,
                        reference_id=f"TXN-DEV-{created_txns:06d}",
                        reason="Customer online order",
                        timestamp=order_date,
                        is_synthetic=True
                    )
                )

            # Generate browsing & click interactions around the purchase
            for _ in range(random.randint(1, 4)):
                browse_prod = random.choice(eligible_prods)
                itype = random.choice(["view", "add_to_cart", "click"])
                weight = 1.0 if itype == "view" else (3.0 if itype == "add_to_cart" else 1.5)
                interactions_to_add.append(
                    CustomerInteraction(
                        customer_id=cust.customer_id,
                        product_id=browse_prod.product_id,
                        interaction_type=itype,
                        rating=None,
                        weight=weight,
                        timestamp=order_date - timedelta(minutes=random.randint(5, 120)),
                        is_synthetic=True
                    )
                )

    # Bulk insert
    print(f"💾 Saving {len(transactions_to_add)} transactions, {len(interactions_to_add)} interactions, and {len(movements_to_add)} inventory movements...")
    db.bulk_save_objects(transactions_to_add)
    db.bulk_save_objects(interactions_to_add)
    db.bulk_save_objects(movements_to_add)
    db.commit()
    print("✅ Finished seeding transactions, interactions, and inventory movements!")


def seed_restock_movements(db: Session):
    """Seeds baseline restock and adjustment movements for all inventory items."""
    existing_restocks = db.execute(
        select(func.count(InventoryMovement.movement_id)).where(InventoryMovement.movement_type == "restock")
    ).scalar() or 0

    if existing_restocks > 10:
        return

    inventories = db.execute(select(Inventory)).scalars().all()
    now = datetime.now(timezone.utc)
    movements = []

    for inv in inventories:
        # Initial restock 60 days ago
        movements.append(
            InventoryMovement(
                inventory_id=inv.inventory_id,
                product_id=inv.product_id,
                movement_type="restock",
                quantity=random.randint(50, 150),
                previous_stock=0,
                new_stock=random.randint(50, 150),
                warehouse=inv.warehouse,
                reference_id=f"RESTOCK-INIT-{inv.inventory_id}",
                reason="Initial inventory intake",
                created_by="Operations Lead",
                timestamp=now - timedelta(days=60),
                is_synthetic=True
            )
        )
        # Low stock replenishment 15 days ago
        if inv.current_stock < inv.reorder_level + 10:
            movements.append(
                InventoryMovement(
                    inventory_id=inv.inventory_id,
                    product_id=inv.product_id,
                    movement_type="restock",
                    quantity=30,
                    previous_stock=inv.current_stock,
                    new_stock=inv.current_stock + 30,
                    warehouse=inv.warehouse,
                    reference_id=f"REPLENISH-ROUTINE-{inv.inventory_id}",
                    reason="Automated replenishment alert fulfillment",
                    created_by="Warehouse Manager",
                    timestamp=now - timedelta(days=15),
                    is_synthetic=True
                )
            )

    db.bulk_save_objects(movements)
    db.commit()
    print(f"📦 Added baseline inventory restock movements ({len(movements)} records).")


def run_seed():
    print("=" * 65)
    print("ShopSense – Milestone 2 Development Data Seeding (idempotent)")
    print("=" * 65)
    db = SessionLocal()
    try:
        seed_warehouses(db)
        enrich_existing_products(db)
        customers = seed_customers(db, target_count=150)
        seed_transactions_and_interactions(db, customers, target_orders=1200)
        seed_restock_movements(db)
        print("\n🎉 ML development dataset seeding completed successfully!")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
