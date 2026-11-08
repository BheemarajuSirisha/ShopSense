from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from app.database import Base


class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(120), nullable=True, index=True)
    full_name = Column(String(150), nullable=True, index=True)
    email = Column(String(150), unique=True, nullable=False, index=True)
    phone = Column(String(50), nullable=True)
    address = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    customer_segment = Column(String(50), nullable=True, default="Regular")  # High-Value, Regular, Occasional, At-Risk
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
    is_synthetic = Column(Boolean, nullable=False, default=False)

    # Relationships
    transactions = relationship("Transaction", back_populates="customer")
    interactions = relationship("CustomerInteraction", back_populates="customer", cascade="all, delete-orphan")
    user = relationship("User", back_populates="customer", uselist=False)
