from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Inventory(Base):
    __tablename__ = "inventory"

    inventory_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    product_id = Column(
        Integer,
        ForeignKey("products.product_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )
    current_stock = Column(Integer, nullable=False, default=0)
    warehouse = Column(String(100), nullable=False, default="Central Warehouse")
    warehouse_id = Column(
        Integer,
        ForeignKey("warehouses.warehouse_id", ondelete="SET NULL"),
        nullable=True
    )
    reorder_level = Column(Integer, nullable=False, default=15)
    last_updated = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=True
    )
    is_synthetic = Column(Boolean, nullable=False, default=False)

    # Relationships
    product = relationship("Product", back_populates="inventory")
    movements = relationship("InventoryMovement", back_populates="inventory", cascade="all, delete-orphan")
