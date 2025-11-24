# E-commerce (Python + Cassandra/Astra)

Projeto de exemplo de e-commerce com CRUD de clientes, vendedores e produtos, além de compras e favoritos. Persistência no Apache Cassandra (DataStax Astra).

## Estrutura de pastas

```
EX4_BDNR/
├─ data.cql                  # Esquema CQL do Cassandra
├─ requirements.txt          # Dependências Python
├─ .env.example              # Exemplo de variáveis de ambiente
├─ scripts/
│  └─ init_db.py             # Aplica o schema no Astra
└─ src/
   ├─ db/connection.py       # Conexão com Astra Cassandra
   ├─ models/entities.py     # Dataclasses das entidades
   ├─ repositories/
   │  ├─ customers.py        # CRUD clientes
   │  ├─ sellers.py          # CRUD vendedores
   │  └─ products.py         # CRUD produtos (com tabelas denormalizadas)
   ├─ services/
   │  ├─ purchases.py        # Serviço de compras (estoque, pedidos)
   │  └─ favorites.py        # Serviço de favoritos por cliente
   └─ main.py                # CLI simples para usar o sistema
```

## Pré-requisitos

- Conta e base no DataStax Astra (modo Cassandra), com Secure Connect Bundle baixado
- Python 3.10+

## Configuração

1. Copie `.env.example` para `.env` e preencha:

```
ASTRA_DB_SECURE_BUNDLE_PATH=c:/caminho/para/secure-connect-<sua-base>.zip
ASTRA_DB_CLIENT_ID=...
ASTRA_DB_CLIENT_SECRET=...
CASSANDRA_KEYSPACE=store
```

2. Instale dependências:

```powershell
python -m venv .venv; . .venv/Scripts/Activate.ps1; pip install -r requirements.txt
```

3. Crie o schema no Astra:

```powershell
python scripts/init_db.py
```

## Uso

Execute a CLI:

```powershell
python -m src.main
```

Você poderá:
- CRUD de clientes, vendedores e produtos
- Efetuar compras, que validam estoque e registram pedido
- Gerenciar favoritos (adicionar/remover/listar por cliente)

## Observações de modelagem

- Cassandra favorece queries específicas, por isso há tabelas duplicadas: `products_by_seller` (listar) e `products_by_id` (buscar por id).
- Compras são gravadas em `purchases_by_customer` (ordenado por `timeuuid` decrescente) e em `purchases_by_id` para lookup.
- Itens de compra usam UDT `purchase_item`. O driver aceita lista de tuplas `(product_id, quantity, price)` compatíveis com o UDT.

## Problemas comuns

- Erro de conexão: verifique `ASTRA_DB_SECURE_BUNDLE_PATH`, `ASTRA_DB_CLIENT_ID`, `ASTRA_DB_CLIENT_SECRET`.
- Permissões: a role usada no token deve ter permissão de `CREATE`/`MODIFY` no keyspace.
- Versão do Python/driver: use a versão do `cassandra-driver` pinada no `requirements.txt`.
