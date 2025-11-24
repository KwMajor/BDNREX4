from decimal import Decimal
from typing import List, Tuple
from uuid import UUID, uuid1, uuid4

from cassandra.query import BatchStatement, SimpleStatement

from src.db.connection import CassandraConnection
from src.repositories.products import ProductsRepository


class PurchasesService:
    def __init__(self):
        self.session = CassandraConnection.get_session()
        self.products_repo = ProductsRepository()
        # Prepare statements for inserts to ensure proper UDT encoding
        self._insert_by_cust = self.session.prepare(
            """
            INSERT INTO purchases_by_customer (customer_id, purchase_time, purchase_id, total, items)
            VALUES (?, ?, ?, ?, ?)
            """
        )
        self._insert_by_id = self.session.prepare(
            """
            INSERT INTO purchases_by_id (purchase_id, customer_id, purchase_time, total, items)
            VALUES (?, ?, ?, ?, ?)
            """
        )

    def place_order(self, customer_id: UUID, items: List[Tuple[UUID, int]]) -> UUID:
        """
        Place an order for a customer.
        items: list of tuples (product_id, quantity)
        Returns: purchase_id
        """
        if not items:
            raise ValueError("Nenhum item informado para a compra.")
        # Validate stock and compute total
        total = Decimal("0")
        product_snapshots = []  # (product, qty)
        for product_id, qty in items:
            product = self.products_repo.get(product_id)
            if not product:
                raise ValueError(f"Product {product_id} not found")
            if qty <= 0:
                raise ValueError("Quantity must be > 0")
            if product.stock < qty:
                raise ValueError(f"Insufficient stock for product {product_id}. Available {product.stock}, requested {qty}")
            line_total = (product.price or Decimal("0")) * qty
            total += line_total
            product_snapshots.append((product, qty))

        purchase_time = uuid1()
        purchase_id = uuid4()

        # Prepare CQL statements
        update_stock_stmt = SimpleStatement(
            "UPDATE products_by_id SET stock=%s WHERE product_id=%s"
        )
        update_stock_by_seller_stmt = SimpleStatement(
            "UPDATE products_by_seller SET stock=%s WHERE seller_id=%s AND product_id=%s"
        )
        # Inserts use prepared statements (with ? placeholders)

        # Build UDT items using registered class (namedtuple) or fallback to tuples
        PurchaseItemUDT = CassandraConnection.get_udt_class('purchase_item')
        if PurchaseItemUDT:
            udt_items = [PurchaseItemUDT(p.product_id, qty, p.price) for p, qty in product_snapshots]
        else:
            # Fallback: sequence in the same order as UDT definition (product_id, quantity, price)
            udt_items = [(p.product_id, qty, p.price) for p, qty in product_snapshots]

        # Apply stock updates in a batch
        batch_updates = BatchStatement()
        for p, qty in product_snapshots:
            new_stock = p.stock - qty
            batch_updates.add(update_stock_stmt, (new_stock, p.product_id))
            batch_updates.add(update_stock_by_seller_stmt, (new_stock, p.seller_id, p.product_id))
        self.session.execute(batch_updates)

        # Insert purchase rows using prepared statements (execute separately to ensure proper UDT binding)
        self.session.execute(self._insert_by_cust, (customer_id, purchase_time, purchase_id, total, udt_items))
        self.session.execute(self._insert_by_id, (purchase_id, customer_id, purchase_time, total, udt_items))
        return purchase_id

    def list_by_customer(self, customer_id: UUID, limit: int = 20):
        rows = self.session.execute(
            SimpleStatement(f"SELECT purchase_time, purchase_id, total, items FROM purchases_by_customer WHERE customer_id=%s LIMIT {int(limit)}"),
            (customer_id,),
        )
        return list(rows)

    def get_by_id(self, purchase_id: UUID):
        row = self.session.execute(
            SimpleStatement("SELECT purchase_id, customer_id, purchase_time, total, items FROM purchases_by_id WHERE purchase_id=%s"),
            (purchase_id,),
        ).one()
        return row
