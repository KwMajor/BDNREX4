from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID, uuid4

from cassandra.query import BatchStatement, SimpleStatement

from src.db.connection import CassandraConnection
from src.models.entities import Product


class ProductsRepository:
    def __init__(self):
        self.session = CassandraConnection.get_session()

    def create(self, seller_id: UUID, name: str, description: str, price: Decimal, stock: int) -> Product:
        product_id = uuid4()
        created_at = datetime.utcnow()
        batch = BatchStatement()
        batch.add(SimpleStatement("""
            INSERT INTO products_by_seller (seller_id, product_id, name, description, price, stock, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """), (seller_id, product_id, name, description, price, stock, created_at))
        batch.add(SimpleStatement("""
            INSERT INTO products_by_id (product_id, seller_id, name, description, price, stock, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """), (product_id, seller_id, name, description, price, stock, created_at))
        self.session.execute(batch)
        return Product(product_id=product_id, seller_id=seller_id, name=name, description=description, price=price, stock=stock, created_at=created_at)

    def get(self, product_id: UUID) -> Optional[Product]:
        row = self.session.execute(
            SimpleStatement("SELECT product_id, seller_id, name, description, price, stock, created_at FROM products_by_id WHERE product_id=%s"),
            (product_id,),
        ).one()
        if not row:
            return None
        return Product(
            product_id=row.product_id,
            seller_id=row.seller_id,
            name=row.name,
            description=row.description,
            price=row.price,
            stock=row.stock,
            created_at=row.created_at,
        )

    def list_by_seller(self, seller_id: UUID, limit: int = 50) -> List[Product]:
        rows = self.session.execute(
            SimpleStatement(f"SELECT seller_id, product_id, name, description, price, stock, created_at FROM products_by_seller WHERE seller_id=%s LIMIT {int(limit)}"),
            (seller_id,),
        )
        return [
            Product(product_id=r.product_id, seller_id=r.seller_id, name=r.name, description=r.description, price=r.price, stock=r.stock, created_at=r.created_at)
            for r in rows
        ]

    def update(self, product_id: UUID, name: Optional[str] = None, description: Optional[str] = None, price: Optional[Decimal] = None, stock: Optional[int] = None) -> bool:
        current = self.get(product_id)
        if not current:
            return False
        new_name = name if name is not None else current.name
        new_desc = description if description is not None else current.description
        new_price = price if price is not None else current.price
        new_stock = stock if stock is not None else current.stock
        batch = BatchStatement()
        batch.add(SimpleStatement("UPDATE products_by_id SET name=%s, description=%s, price=%s, stock=%s WHERE product_id=%s"), (new_name, new_desc, new_price, new_stock, product_id))
        batch.add(SimpleStatement("UPDATE products_by_seller SET name=%s, description=%s, price=%s, stock=%s WHERE seller_id=%s AND product_id=%s"), (new_name, new_desc, new_price, new_stock, current.seller_id, product_id))
        self.session.execute(batch)
        return True

    def delete(self, product_id: UUID) -> bool:
        current = self.get(product_id)
        if not current:
            return False
        batch = BatchStatement()
        batch.add(SimpleStatement("DELETE FROM products_by_id WHERE product_id=%s"), (product_id,))
        batch.add(SimpleStatement("DELETE FROM products_by_seller WHERE seller_id=%s AND product_id=%s"), (current.seller_id, product_id))
        self.session.execute(batch)
        return True
