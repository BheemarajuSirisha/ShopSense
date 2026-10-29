from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query, Header, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.recommendation_service import (
    get_recommendations_for_user,
    get_recommendation_evaluation,
    record_customer_interaction,
)
from app.routes.inventory import get_optional_user

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


class InteractionRequest(BaseModel):
    product_id: int = Field(..., gt=0)
    customer_id: Optional[int] = None
    interaction_type: str = Field(..., description="click, view, add_to_cart, rating, purchase")
    rating: Optional[float] = Field(None, ge=1.0, le=5.0)


@router.get("")
def get_recommendations(
    customer_id: Optional[int] = Query(None, description="Customer ID for personalized recommendations"),
    limit: int = Query(5, ge=1, le=20),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Returns Top N recommendations using Item-Based Collaborative Filtering (Cosine Similarity).
    Automatically takes customer_id from authenticated JWT if available.
    Excludes out-of-stock / unavailable items and already purchased products.
    Falls back gracefully to popular/trending items for cold-start new users.
    """
    user = get_optional_user(authorization)
    target_customer_id = customer_id
    if user and user.get("role") == "customer" and user.get("customer_id"):
        target_customer_id = user["customer_id"]

    return get_recommendations_for_user(
        db,
        customer_id=target_customer_id,
        n=limit
    )


@router.get("/evaluation")
def recommendation_evaluation(
    k: int = Query(5, ge=1, le=10),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Evaluates collaborative filtering on held-out interaction data:
    - Precision@K
    - Recall@K
    - Category Relevance (% matching user's taste profile)
    - Catalog Coverage (% of catalog items recommended)
    - Empirical CTR from actual click/view interaction history
    - Target (75%) validation status and methodology explanation
    """
    return get_recommendation_evaluation(db, k=k)


@router.post("/interactions")
@router.post("/click")
def track_interaction(
    req: InteractionRequest,
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Tracks customer product interaction (click, view, add_to_cart)
    for real-time recommendation refinement and empirical CTR calculation.
    """
    user = get_optional_user(authorization)
    c_id = req.customer_id
    if user and user.get("customer_id"):
        c_id = user["customer_id"]
    if not c_id:
        c_id = 1  # Default to demo customer

    return record_customer_interaction(
        db,
        customer_id=c_id,
        product_id=req.product_id,
        interaction_type=req.interaction_type,
        rating=req.rating
    )
