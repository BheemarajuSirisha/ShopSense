from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"

    movement_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    inventory_id = Column(
        Integer,
        ForeignKey("inventory.inventory_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    product_id = Column(
        Integer,
        ForeignKey("products.product_id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    movement_type = Column(String(50), nullable=False, index=True)  # sale, cancel, restock, adjustment
    quantity = Column(Integer, nullable=False)
    previous_stock = Column(Integer, nullable=True)
    new_stock = Column(Integer, nullable=True)
    warehouse = Column(String(100), nullable=True)
    reference_id = Column(String(100), nullable=True)
    reason = Column(String(255), nullable=True)
    created_by = Column(String(100), nullable=True)
    timestamp = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True
    )
    is_synthetic = Column(Boolean, nullable=False, default=False)

    # Relationships
    inventory = relationship("Inventory", back_populates="movements")
    product = relationship("Product", back_populates="movements")
