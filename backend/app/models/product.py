from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base


class Product(Base):
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    product_name = Column(String(150), nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    subcategory = Column(String(100), nullable=True)
    price = Column(Float, nullable=False)
    cost_price = Column(Float, nullable=True, default=0.0)
    stock = Column(Integer, nullable=False, default=0)
    description = Column(String(500), nullable=True)
    availability = Column(String(50), nullable=False, default="in_stock")
    status = Column(String(50), nullable=False, default="active")
    vendor_id = Column(Integer, ForeignKey("vendors.vendor_id", ondelete="CASCADE"), nullable=False, index=True)
    is_synthetic = Column(Boolean, nullable=False, default=False)

    # Relationships
    vendor = relationship("Vendor", back_populates="products")
    inventory = relationship("Inventory", back_populates="product", uselist=False, cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="product", cascade="all, delete-orphan")
    movements = relationship("InventoryMovement", back_populates="product", cascade="all, delete-orphan")
    interactions = relationship("CustomerInteraction", back_populates="product", cascade="all, delete-orphan")
