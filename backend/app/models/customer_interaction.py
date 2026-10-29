from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class CustomerInteraction(Base):
    __tablename__ = "customer_interactions"

    interaction_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    customer_id = Column(
        Integer,
        ForeignKey("customers.customer_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    product_id = Column(
        Integer,
        ForeignKey("products.product_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    interaction_type = Column(String(50), nullable=False, index=True)  # purchase, rating, view, add_to_cart, click
    rating = Column(Float, nullable=True)  # 1.0 - 5.0
    weight = Column(Float, nullable=False, default=1.0)
    timestamp = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )
    is_synthetic = Column(Boolean, nullable=False, default=False)

    # Relationships
    customer = relationship("Customer", back_populates="interactions")
    product = relationship("Product", back_populates="interactions")
