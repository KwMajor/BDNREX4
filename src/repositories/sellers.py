from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from cassandra.query import SimpleStatement

from src.db.connection import CassandraConnection
from src.models.entities import Seller


class SellersRepository:
    def __init__(self):
        self.session = CassandraConnection.get_session()

    def create(self, name: str, email: str) -> Seller:
        seller_id = uuid4()
        created_at = datetime.utcnow()
        self.session.execute(
            SimpleStatement(
                "INSERT INTO sellers (id, name, email, created_at) VALUES (%s, %s, %s, %s)",
            ),
            (seller_id, name, email, created_at),
        )
        return Seller(id=seller_id, name=name, email=email, created_at=created_at)

    def get(self, seller_id: UUID) -> Optional[Seller]:
        row = self.session.execute(
            SimpleStatement("SELECT id, name, email, created_at FROM sellers WHERE id=%s"),
            (seller_id,),
        ).one()
        if not row:
            return None
        return Seller(id=row.id, name=row.name, email=row.email, created_at=row.created_at)

    def list(self, limit: int = 50) -> List[Seller]:
        rows = self.session.execute(SimpleStatement(f"SELECT id, name, email, created_at FROM sellers LIMIT {int(limit)}"))
        return [Seller(id=r.id, name=r.name, email=r.email, created_at=r.created_at) for r in rows]

    def update(self, seller_id: UUID, name: Optional[str] = None, email: Optional[str] = None) -> bool:
        current = self.get(seller_id)
        if not current:
            return False
        new_name = name if name is not None else current.name
        new_email = email if email is not None else current.email
        self.session.execute(
            SimpleStatement("UPDATE sellers SET name=%s, email=%s WHERE id=%s"),
            (new_name, new_email, seller_id),
        )
        return True

    def delete(self, seller_id: UUID) -> bool:
        self.session.execute(SimpleStatement("DELETE FROM sellers WHERE id=%s"), (seller_id,))
        return True
