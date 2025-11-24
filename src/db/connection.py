import os
from dotenv import load_dotenv
from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
from cassandra.policies import RoundRobinPolicy
import time
from cassandra.auth import PlainTextAuthProvider
from cassandra.policies import RoundRobinPolicy
from cassandra.query import SimpleStatement
from collections import namedtuple

load_dotenv()

ASTRA_DB_SECURE_BUNDLE_PATH = os.getenv("ASTRA_DB_SECURE_BUNDLE_PATH")
ASTRA_DB_CLIENT_ID = os.getenv("ASTRA_DB_CLIENT_ID")
ASTRA_DB_CLIENT_SECRET = os.getenv("ASTRA_DB_CLIENT_SECRET")
CASSANDRA_KEYSPACE = os.getenv("CASSANDRA_KEYSPACE", "store")

class CassandraConnection:
    _cluster = None
    _session = None
    _udt_types = {}

    @classmethod
    def get_session(cls):
        if cls._session:
            return cls._session

        if not (ASTRA_DB_SECURE_BUNDLE_PATH and ASTRA_DB_CLIENT_ID and ASTRA_DB_CLIENT_SECRET):
            raise RuntimeError("Missing Astra DB environment variables. Please set ASTRA_DB_SECURE_BUNDLE_PATH, ASTRA_DB_CLIENT_ID, ASTRA_DB_CLIENT_SECRET.")

        cloud_config = { 'secure_connect_bundle': ASTRA_DB_SECURE_BUNDLE_PATH }
        auth_provider = PlainTextAuthProvider(ASTRA_DB_CLIENT_ID, ASTRA_DB_CLIENT_SECRET)

        # Retry connection a few times for robustness
        last_exc = None
        for attempt in range(1, 6):
            try:
                cls._cluster = Cluster(
                    cloud=cloud_config,
                    auth_provider=auth_provider,
                    load_balancing_policy=RoundRobinPolicy(),
                )
                cls._session = cls._cluster.connect(CASSANDRA_KEYSPACE)
                # Sanity query
                cls._session.execute(SimpleStatement("SELECT now() FROM system.local"))
                # Register UDTs for encode/decode convenience
                try:
                    PurchaseItemUDT = namedtuple('PurchaseItemUDT', ['product_id', 'quantity', 'price'])
                    cls._cluster.register_user_type(CASSANDRA_KEYSPACE, 'purchase_item', PurchaseItemUDT)
                    cls._udt_types['purchase_item'] = PurchaseItemUDT
                except Exception:
                    pass
                return cls._session
            except Exception as e:
                last_exc = e
                time.sleep(1.5 * attempt)
        raise last_exc

    @classmethod
    def shutdown(cls):
        if cls._session:
            cls._session.shutdown()
            cls._session = None
        if cls._cluster:
            cls._cluster.shutdown()
            cls._cluster = None

    @classmethod
    def get_udt_class(cls, name: str):
        if not cls._session:
            cls.get_session()
        return cls._udt_types.get(name)
