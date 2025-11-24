import os
from dotenv import load_dotenv
from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider

load_dotenv()

ASTRA_DB_SECURE_BUNDLE_PATH = os.getenv("ASTRA_DB_SECURE_BUNDLE_PATH")
ASTRA_DB_CLIENT_ID = os.getenv("ASTRA_DB_CLIENT_ID")
ASTRA_DB_CLIENT_SECRET = os.getenv("ASTRA_DB_CLIENT_SECRET")
CASSANDRA_KEYSPACE = os.getenv("CASSANDRA_KEYSPACE", "store")

root_dir = os.path.dirname(os.path.dirname(__file__))
schema_path = os.path.join(root_dir, 'data.cql')


def run():
    cloud_config = { 'secure_connect_bundle': ASTRA_DB_SECURE_BUNDLE_PATH }
    auth_provider = PlainTextAuthProvider(ASTRA_DB_CLIENT_ID, ASTRA_DB_CLIENT_SECRET)
    cluster = Cluster(cloud=cloud_config, auth_provider=auth_provider)
    session = cluster.connect()

    # Ensure we are in the target keyspace; Astra tokens usually cannot CREATE KEYSPACE
    try:
        session.set_keyspace(CASSANDRA_KEYSPACE)
        print('Using keyspace', CASSANDRA_KEYSPACE)
    except Exception as e:
        raise RuntimeError(f"Falha ao usar o keyspace '{CASSANDRA_KEYSPACE}'. Verifique se ele existe no Astra e se o token tem acesso. Erro: {e}")

    with open(schema_path, 'r', encoding='utf-8') as f:
        cql = f.read()
    # naive split by ';' and filter comments/empties
    statements = []
    buff = ''
    for line in cql.splitlines():
        line = line.strip()
        if not line or line.startswith('--'):
            continue
        buff += ' ' + line
        if line.endswith(';'):
            statements.append(buff)
            buff = ''
    if buff:
        statements.append(buff)

    for stmt in statements:
        s = stmt.strip()
        if not s:
            continue
        # Ignore keyspace DDL which usually requires higher privileges in Astra
        if s.upper().startswith("CREATE KEYSPACE") or s.upper().startswith("ALTER KEYSPACE") or s.upper().startswith("DROP KEYSPACE"):
            print('> SKIP keyspace DDL:', s[:120] + ('...' if len(s) > 120 else ''))
            continue

        s_exec = (
            s.replace(' ml_db.', f' {CASSANDRA_KEYSPACE}.')
             .replace(' store.', f' {CASSANDRA_KEYSPACE}.')
             .replace(' ML_DB.', f' {CASSANDRA_KEYSPACE}.')
             .replace(' STORE.', f' {CASSANDRA_KEYSPACE}.')
        )
        print('> ', s_exec[:120] + ('...' if len(s_exec) > 120 else ''))
        session.execute(s_exec)

    # keyspace already set above

    # Safety: verify purchases_by_customer.items type matches list<frozen<purchase_item>>
    try:
        row = session.execute(
            "SELECT type FROM system_schema.columns WHERE keyspace_name=%s AND table_name=%s AND column_name=%s",
            (CASSANDRA_KEYSPACE, 'purchases_by_customer', 'items'),
        ).one()
        expected = 'list<frozen<purchase_item>>'
        if row and row.type != expected:
            print(f"[fix] A coluna items está como {row.type}, esperado {expected}. Recriando tabelas de compras...")
            session.execute("DROP TABLE IF EXISTS purchases_by_customer")
            session.execute("DROP TABLE IF EXISTS purchases_by_id")
            session.execute("""
                CREATE TABLE IF NOT EXISTS purchases_by_customer (
                    customer_id uuid,
                    purchase_time timeuuid,
                    purchase_id uuid,
                    total decimal,
                    items list<frozen<purchase_item>>,
                    PRIMARY KEY ((customer_id), purchase_time)
                ) WITH CLUSTERING ORDER BY (purchase_time DESC);
            """)
            session.execute("""
                CREATE TABLE IF NOT EXISTS purchases_by_id (
                    purchase_id uuid PRIMARY KEY,
                    customer_id uuid,
                    purchase_time timeuuid,
                    total decimal,
                    items list<frozen<purchase_item>>
                );
            """)
            print("[fix] Tabelas de compras recriadas com o tipo correto.")
    except Exception as e:
        print("[warn] Não foi possível verificar/recriar o tipo de items:", e)

    session.shutdown()
    cluster.shutdown()


if __name__ == '__main__':
    run()
