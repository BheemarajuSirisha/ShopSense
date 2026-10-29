from typing import Dict, Any, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.vendor import Vendor
from app.models.customer_interaction import CustomerInteraction
from app.ml.recommendation import (
    train_item_collaborative_filtering,
    get_top_n_recommendations,
    evaluate_recommendation_system,
)
from app.utils.helpers import utc_now


def build_catalog_dictionary(db: Session) -> Dict[int, Dict[str, Any]]:
    """Builds an in-memory dictionary of catalog products joined with inventory and vendor names."""
    query = (
        select(
            Product,
            Inventory.current_stock,
            Inventory.warehouse,
            Vendor.business_name.label("vendor_name")
        )
        .outerjoin(Inventory, Product.product_id == Inventory.product_id)
        .join(Vendor, Product.vendor_id == Vendor.vendor_id)
    )
    rows = db.execute(query).all()

    catalog = {}
    for prod, curr_stock, wh, vend_name in rows:
        catalog[prod.product_id] = {
            "product_id": prod.product_id,
            "product_name": prod.product_name,
            "category": prod.category,
            "subcategory": prod.subcategory or "General",
            "price": float(prod.price),
            "cost_price": float(prod.cost_price or (prod.price * 0.60)),
            "vendor_id": prod.vendor_id,
            "vendor_name": vend_name,
            "current_stock": curr_stock if curr_stock is not None else prod.stock,
            "warehouse": wh or "Central Hub Warehouse",
            "availability": prod.availability or ("out_of_stock" if (curr_stock or prod.stock) <= 0 else "in_stock"),
            "status": prod.status or "active",
            "description": prod.description,
        }
    return catalog


def get_recommendations_for_user(
    db: Session,
    customer_id: Optional[int] = None,
    n: int = 5,
) -> List[Dict[str, Any]]:
    """
    Returns Top N personalized recommendations for a customer.
    If new customer, provides popular and category-trending fallbacks.
    Excludes unavailable and out-of-stock items.
    """
    catalog = build_catalog_dictionary(db)

    # Fetch recent interactions from DB
    interactions_rows = db.execute(
        select(CustomerInteraction).order_by(CustomerInteraction.timestamp.desc()).limit(10000)
    ).scalars().all()

    interactions_data = [
        {
            "customer_id": item.customer_id,
            "product_id": item.product_id,
            "interaction_type": item.interaction_type,
            "weight": item.weight,
            "timestamp": item.timestamp,
        }
        for item in interactions_rows
    ]

    model_state = train_item_collaborative_filtering(interactions_data, list(catalog.values()))

    return get_top_n_recommendations(
        customer_id=customer_id,
        model_state=model_state,
        catalog=catalog,
        n=n,
        exclude_purchased=True
    )


def get_recommendation_evaluation(db: Session, k: int = 5) -> Dict[str, Any]:
    """
    Evaluates collaborative filtering on held-out interaction data from PostgreSQL.
    Reports real measured Precision@K, Recall@K, Category Relevance, and Coverage.
    """
    catalog = build_catalog_dictionary(db)
    interactions_rows = db.execute(
        select(CustomerInteraction).order_by(CustomerInteraction.timestamp.asc()).limit(15000)
    ).scalars().all()

    interactions_data = [
        {
            "customer_id": item.customer_id,
            "product_id": item.product_id,
            "interaction_type": item.interaction_type,
            "weight": item.weight,
            "timestamp": item.timestamp,
        }
        for item in interactions_rows
    ]

    return evaluate_recommendation_system(
        interactions=interactions_data,
        catalog=catalog,
        k=k,
        holdout_ratio=0.20
    )


def record_customer_interaction(
    db: Session,
    customer_id: int,
    product_id: int,
    interaction_type: str,
    rating: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Records customer product interactions (click, view, add_to_cart, rating, purchase)
    for CTR computation and real-time recommendation refinement.
    """
    weight_map = {
        "purchase": 5.0,
        "rating": rating if rating is not None else 4.0,
        "add_to_cart": 3.0,
        "click": 1.5,
        "view": 1.0,
    }
    weight = weight_map.get(interaction_type.lower(), 1.0)

    interaction = CustomerInteraction(
        customer_id=customer_id,
        product_id=product_id,
        interaction_type=interaction_type.lower(),
        rating=rating,
        weight=weight,
        timestamp=utc_now(),
        is_synthetic=False
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)

    return {
        "interaction_id": interaction.interaction_id,
        "customer_id": customer_id,
        "product_id": product_id,
        "interaction_type": interaction.interaction_type,
        "timestamp": interaction.timestamp,
    }
