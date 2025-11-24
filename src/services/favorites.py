from datetime import datetime
from typing import List
from uuid import UUID

from cassandra.query import SimpleStatement

from src.db.connection import CassandraConnection
from src.repositories.products import ProductsRepository


class FavoritesService:
    def __init__(self):
        self.session = CassandraConnection.get_session()
        self.products_repo = ProductsRepository()

    def add_favorite(self, customer_id: UUID, product_id: UUID) -> None:
        self.session.execute(
            SimpleStatement("INSERT INTO favorites_by_customer (customer_id, product_id, added_at) VALUES (%s, %s, %s)")
            , (customer_id, product_id, datetime.utcnow())
        )

    def remove_favorite(self, customer_id: UUID, product_id: UUID) -> None:
        self.session.execute(
            SimpleStatement("DELETE FROM favorites_by_customer WHERE customer_id=%s AND product_id=%s"),
            (customer_id, product_id),
        )

    def list_favorites(self, customer_id: UUID) -> List[dict]:
        rows = self.session.execute(
            SimpleStatement("SELECT product_id, added_at FROM favorites_by_customer WHERE customer_id=%s"),
            (customer_id,),
        )
        results = []
        for r in rows:
            prod = self.products_repo.get(r.product_id)
            results.append({
                "product_id": r.product_id,
                "added_at": r.added_at,
                "product": {
                    "name": prod.name if prod else None,
                    "price": str(prod.price) if prod else None,
                    "seller_id": str(prod.seller_id) if prod else None,
                }
            })
        return results
