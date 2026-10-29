from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class InventoryBase(BaseModel):
    product_id: int = Field(..., gt=0)
    current_stock: int = Field(..., ge=0)
    warehouse: str = Field(..., min_length=2, max_length=100)
    reorder_level: int = Field(15, ge=0)


class InventoryUpdate(BaseModel):
    current_stock: Optional[int] = Field(None, ge=0)
    warehouse: Optional[str] = Field(None, min_length=2, max_length=100)
    reorder_level: Optional[int] = Field(None, ge=0)


class InventoryResponse(InventoryBase):
    inventory_id: int
    product_name: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    price: Optional[float] = None
    cost_price: Optional[float] = None
    vendor_id: Optional[int] = None
    vendor_name: Optional[str] = None
    availability: Optional[str] = "in_stock"
    status: Optional[str] = "active"
    last_updated: Optional[datetime] = None
    is_low_stock: bool = False

    model_config = ConfigDict(from_attributes=True)


class WarehouseResponse(BaseModel):
    warehouse_id: int
    warehouse_name: str
    location: str
    capacity: int
    is_active: bool
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class InventoryMovementCreate(BaseModel):
    product_id: int
    movement_type: str = Field(..., description="sale, cancel, restock, adjustment")
    quantity: int = Field(..., gt=0)
    warehouse: Optional[str] = None
    reference_id: Optional[str] = None
    reason: Optional[str] = None


class InventoryMovementResponse(BaseModel):
    movement_id: int
    inventory_id: int
    product_id: int
    product_name: Optional[str] = None
    movement_type: str
    quantity: int
    previous_stock: Optional[int] = None
    new_stock: Optional[int] = None
    warehouse: Optional[str] = None
    reference_id: Optional[str] = None
    reason: Optional[str] = None
    created_by: Optional[str] = None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductTurnoverItem(BaseModel):
    product_id: int
    product_name: str
    category: str
    cogs: float
    units_sold: int
    current_stock: int
    inventory_value: float
    turnover_rate: float


class TurnoverResponse(BaseModel):
    turnover_rate: float
    cogs: float
    average_inventory_value: float
    total_units_sold: int
    total_units_in_stock: int
    period_days: int
    high_turnover_products: List[ProductTurnoverItem]
    low_turnover_products: List[ProductTurnoverItem]


class LowStockAlert(BaseModel):
    product_id: int
    product_name: str
    category: str
    vendor_id: int
    vendor_name: str
    current_stock: int
    reorder_level: int
    shortage: int
    status: str  # In Stock, Low Stock, Out of Stock
    recommended_action: str


class ReplenishmentRecommendation(BaseModel):
    product_id: int
    product_name: str
    category: str
    vendor_id: int
    vendor_name: str
    current_stock: int
    reorder_level: int
    target_stock: int
    forecast_daily_demand: float
    suggested_quantity: int
    priority: str  # High, Medium, Low
    reason: str


class ReplenishmentConfirmRequest(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)
    warehouse: Optional[str] = None
    notes: Optional[str] = None
