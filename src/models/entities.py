from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

@dataclass
class Customer:
    id: UUID
    name: str
    email: str
    created_at: datetime

@dataclass
class Seller:
    id: UUID
    name: str
    email: str
    created_at: datetime

@dataclass
class Product:
    product_id: UUID
    seller_id: UUID
    name: str
    description: str
    price: Decimal
    stock: int
    created_at: datetime

@dataclass
class PurchaseItem:
    product_id: UUID
    quantity: int
    price: Decimal

@dataclass
class Purchase:
    purchase_id: UUID
    customer_id: UUID
    purchase_time_uuid: UUID
    total: Decimal
    items: List[PurchaseItem]
