from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from cassandra.query import SimpleStatement

from src.db.connection import CassandraConnection
from src.models.entities import Customer


class CustomersRepository:
    def __init__(self):
        self.session = CassandraConnection.get_session()

    def create(self, name: str, email: str) -> Customer:
        customer_id = uuid4()
        created_at = datetime.utcnow()
        self.session.execute(
            SimpleStatement(
                "INSERT INTO customers (id, name, email, created_at) VALUES (%s, %s, %s, %s)",
            ),
            (customer_id, name, email, created_at),
        )
        return Customer(id=customer_id, name=name, email=email, created_at=created_at)

    def get(self, customer_id: UUID) -> Optional[Customer]:
        row = self.session.execute(
            SimpleStatement("SELECT id, name, email, created_at FROM customers WHERE id=%s"),
            (customer_id,),
        ).one()
        if not row:
            return None
        return Customer(
            id=row.id,
            name=row.name,
            email=row.email,
            created_at=row.created_at,
        )

    def list(self, limit: int = 50) -> List[Customer]:
        rows = self.session.execute(SimpleStatement(f"SELECT id, name, email, created_at FROM customers LIMIT {int(limit)}"))
        return [Customer(id=r.id, name=r.name, email=r.email, created_at=r.created_at) for r in rows]

    def update(self, customer_id: UUID, name: Optional[str] = None, email: Optional[str] = None) -> bool:
        current = self.get(customer_id)
        if not current:
            return False
        new_name = name if name is not None else current.name
        new_email = email if email is not None else current.email
        self.session.execute(
            SimpleStatement("UPDATE customers SET name=%s, email=%s WHERE id=%s"),
            (new_name, new_email, customer_id),
        )
        return True

    def delete(self, customer_id: UUID) -> bool:
        self.session.execute(SimpleStatement("DELETE FROM customers WHERE id=%s"), (customer_id,))
        return True
