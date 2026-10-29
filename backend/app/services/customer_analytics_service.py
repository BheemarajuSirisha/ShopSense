from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc
from app.models.customer import Customer
from app.models.transaction import Transaction
from app.models.product import Product
from app.models.vendor import Vendor
from app.ml.segmentation import perform_customer_segmentation
from app.utils.helpers import utc_now


def get_customer_behavioral_profiles(db: Session, vendor_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Computes per-customer behavioral KPIs from actual transactional history:
    - total_orders
    - total_spent
    - average_order_value
    - purchase_frequency (orders per month)
    - recency_days
    - favorite_category
    """
    now = utc_now()

    # Query customer transactions
    query = (
        select(
            Customer.customer_id,
            Customer.name,
            Customer.email,
            Customer.city,
            Customer.state,
            Customer.created_at,
            Customer.customer_segment,
            func.count(Transaction.transaction_id).label("total_orders"),
            func.coalesce(func.sum(Transaction.amount), 0.0).label("total_spent"),
            func.max(Transaction.transaction_date).label("last_purchase_date"),
        )
        .join(Transaction, Customer.customer_id == Transaction.customer_id)
        .where(Transaction.status == "completed")
    )

    if vendor_id:
        query = query.where(Transaction.vendor_id == vendor_id)

    query = query.group_by(Customer.customer_id)
    rows = db.execute(query).all()

    # Map favorite category per customer
    fav_cat_query = (
        select(
            Transaction.customer_id,
            Product.category,
            func.count(Transaction.transaction_id).label("cat_count")
        )
        .join(Product, Transaction.product_id == Product.product_id)
        .where(Transaction.status == "completed")
    )
    if vendor_id:
        fav_cat_query = fav_cat_query.where(Transaction.vendor_id == vendor_id)

    fav_cat_query = fav_cat_query.group_by(Transaction.customer_id, Product.category)
    cat_rows = db.execute(fav_cat_query).all()

    customer_fav_cats = {}
    for c_id, cat, count in cat_rows:
        if c_id not in customer_fav_cats or count > customer_fav_cats[c_id][1]:
            customer_fav_cats[c_id] = (cat, count)

    profiles = []
    for r in rows:
        c_id = r[0]
        name = r[1]
        email = r[2]
        city = r[3]
        state = r[4]
        created_at = r[5]
        curr_segment = r[6]
        orders = int(r[7] or 0)
        spent = round(float(r[8] or 0.0), 2)
        last_dt = r[9]

        aov = round(spent / max(1, orders), 2)

        if last_dt:
            # Normalize to utc datetime
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            recency_days = max(0, (now - last_dt).days)
        else:
            recency_days = 180

        # Account age in months
        age_days = max(1, (now - (created_at.replace(tzinfo=timezone.utc) if created_at.tzinfo is None else created_at)).days)
        months_active = max(1.0, age_days / 30.0)
        freq = round(orders / months_active, 2)

        fav_cat = customer_fav_cats.get(c_id, ("General", 0))[0]

        profiles.append({
            "customer_id": c_id,
            "name": name,
            "email": email,
            "city": city,
            "state": state,
            "total_orders": orders,
            "total_spent": spent,
            "average_order_value": aov,
            "purchase_frequency": freq,
            "recency_days": recency_days,
            "favorite_category": fav_cat,
            "customer_segment": curr_segment or "Regular",
        })

    return profiles


def get_customer_segments_analytics(db: Session, vendor_id: Optional[int] = None) -> Dict[str, Any]:
    """
    Runs K-Means segmentation on real customer transactional behavior
    and returns segment profiles, cluster distributions, and silhouette evaluation.
    """
    profiles = get_customer_behavioral_profiles(db, vendor_id=vendor_id)
    segment_result = perform_customer_segmentation(profiles)

    # Persist assigned segment to database if run across all marketplace customers
    if not vendor_id and segment_result.get("customer_assignments"):
        assignments = segment_result["customer_assignments"]
        for c_id, seg in assignments.items():
            cust = db.execute(select(Customer).where(Customer.customer_id == c_id)).scalar_one_or_none()
            if cust and cust.customer_segment != seg:
                cust.customer_segment = seg
        db.commit()

    return segment_result


def get_customer_analytics_dashboard(
    db: Session,
    user_role: str = "admin",
    vendor_id: Optional[int] = None,
    customer_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Comprehensive Customer Analytics Dashboard with strict privacy enforcement:
    - Customer: returns ONLY personal insights (own spend, order history, favorite category).
    - Vendor: returns ONLY aggregated marketplace statistics for their own goods (NO private names/emails).
    - Admin: returns marketplace-wide metrics, segment breakdowns, and top customers.
    """
    # 1. Customer Persona: Private self-view
    if user_role == "customer" and customer_id:
        cust = db.execute(select(Customer).where(Customer.customer_id == customer_id)).scalar_one_or_none()
        if not cust:
            return {"status": "not_found", "message": "Customer profile not found"}

        txns = db.execute(
            select(Transaction, Product.product_name, Product.category)
            .join(Product, Transaction.product_id == Product.product_id)
            .where(Transaction.customer_id == customer_id)
            .order_by(Transaction.transaction_date.desc())
        ).all()

        total_orders = len(txns)
        total_spent = sum(float(t[0].amount) for t in txns)
        aov = round(total_spent / max(1, total_orders), 2)

        return {
            "customer_id": customer_id,
            "name": cust.name,
            "email": cust.email,
            "customer_segment": cust.customer_segment,
            "total_orders": total_orders,
            "total_spent": round(total_spent, 2),
            "average_order_value": aov,
            "recent_orders": [
                {
                    "transaction_id": t[0].transaction_id,
                    "product_name": t[1],
                    "category": t[2],
                    "amount": float(t[0].amount),
                    "quantity": t[0].quantity,
                    "date": t[0].transaction_date.strftime("%Y-%m-%d"),
                }
                for t in txns[:10]
            ],
            "privacy_mode": "customer_private_view"
        }

    # 2. Vendor or Admin Persona
    profiles = get_customer_behavioral_profiles(db, vendor_id=vendor_id)
    total_customers = len(profiles)

    if total_customers == 0:
        return {
            "total_customers_analyzed": 0,
            "total_spending": 0.0,
            "average_order_value": 0.0,
            "average_orders_per_customer": 0.0,
            "segment_distribution": [],
            "top_customers": [],
            "category_preferences": [],
            "privacy_notice": "Vendor mode: customer identities are anonymized." if user_role == "vendor" else "Full Admin view."
        }

    total_spent = round(sum(p["total_spent"] for p in profiles), 2)
    total_orders = sum(p["total_orders"] for p in profiles)
    aov = round(total_spent / max(1, total_orders), 2)
    avg_orders = round(total_orders / max(1, total_customers), 1)

    # Segments
    seg_result = perform_customer_segmentation(profiles)

    # Category breakdown
    cat_counts = {}
    for p in profiles:
        cat = p["favorite_category"]
        cat_counts[cat] = cat_counts.get(cat, 0) + 1

    category_prefs = [
        {"category": k, "customer_count": v, "share_pct": round((v / total_customers) * 100, 1)}
        for k, v in sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    # Top Customers: Anonymized for Vendor, full for Admin
    sorted_profiles = sorted(profiles, key=lambda x: x["total_spent"], reverse=True)[:10]

    if user_role == "vendor":
        top_customers = [
            {
                "customer_id": f"CUST-ANON-{p['customer_id']:04d}",
                "location": f"{p['city']}, {p['state']}",
                "total_orders": p["total_orders"],
                "total_spent": p["total_spent"],
                "average_order_value": p["average_order_value"],
                "segment": p["customer_segment"],
            }
            for p in sorted_profiles
        ]
    else:
        top_customers = [
            {
                "customer_id": p["customer_id"],
                "name": p["name"],
                "email": p["email"],
                "location": f"{p['city']}, {p['state']}",
                "total_orders": p["total_orders"],
                "total_spent": p["total_spent"],
                "average_order_value": p["average_order_value"],
                "segment": p["customer_segment"],
            }
            for p in sorted_profiles
        ]

    return {
        "total_customers_analyzed": total_customers,
        "total_spending": total_spent,
        "average_order_value": aov,
        "average_orders_per_customer": avg_orders,
        "segment_distribution": seg_result.get("segments", []),
        "silhouette_evaluation": {
            "k": seg_result.get("k", 4),
            "score": seg_result.get("silhouette_score", 0.0),
            "target_threshold": 0.85,
            "target_met": seg_result.get("target_met", False),
            "explanation": seg_result.get("explanation", ""),
        },
        "top_customers": top_customers,
        "category_preferences": category_prefs,
        "privacy_notice": "Vendor privacy enforced: customer identities are anonymized." if user_role == "vendor" else "Platform Admin View: Unrestricted Marketplace Analytics.",
    }
