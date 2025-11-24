import os
from decimal import Decimal
from uuid import UUID

from dotenv import load_dotenv
from tabulate import tabulate

from src.repositories.customers import CustomersRepository
from src.repositories.sellers import SellersRepository
from src.repositories.products import ProductsRepository
from src.services.favorites import FavoritesService
from src.services.purchases import PurchasesService

load_dotenv()

customers_repo = CustomersRepository()
sellers_repo = SellersRepository()
products_repo = ProductsRepository()
favorites_svc = FavoritesService()
purchases_svc = PurchasesService()


def prompt(msg: str) -> str:
    return input(msg).strip()


def ask_uuid(label: str, allow_empty: bool = True) -> UUID | None:
    s = prompt(label)
    if not s:
        return None if allow_empty else None
    try:
        return UUID(s)
    except Exception:
        print("ID inválido.")
        return None


def main_menu():
    while True:
        print("\n=== E-commerce (Cassandra/Astra) ===")
        print("1) Clientes")
        print("2) Vendedores")
        print("3) Produtos")
        print("4) Compras")
        print("5) Favoritos")
        print("0) Sair")
        choice = prompt("> ")
        if choice == "1":
            menu_customers()
        elif choice == "2":
            menu_sellers()
        elif choice == "3":
            menu_products()
        elif choice == "4":
            menu_purchases()
        elif choice == "5":
            menu_favorites()
        elif choice == "0":
            break


def select_from_list(title: str, rows: list[list], items: list):
    """
    Exibe uma lista numerada e retorna o item escolhido (ou None se cancelar).
    rows: linhas para exibição (sem a coluna do índice, ela será adicionada aqui)
    items: objetos correspondentes às linhas
    """
    if not items:
        print("Nenhum registro disponível.")
        return None
    numbered = [[i + 1, *r] for i, r in enumerate(rows)]
    print(f"\n{title}")
    print(tabulate(numbered, headers=["#", *([f"col{i+1}" for i in range(len(rows[0]))])]))
    while True:
        sel = prompt("Selecione o número (0 para cancelar): ")
        if sel == "0":
            return None
        try:
            idx = int(sel)
            if 1 <= idx <= len(items):
                return items[idx - 1]
        except Exception:
            pass
        print("Opção inválida. Tente novamente.")


def choose_customer():
    items = customers_repo.list()
    rows = [[str(c.id), c.name, c.email] for c in items]
    return select_from_list("Clientes:", rows, items)


def choose_seller():
    items = sellers_repo.list()
    rows = [[str(s.id), s.name, s.email] for s in items]
    return select_from_list("Vendedores:", rows, items)


def choose_product_for_seller(seller_id: UUID):
    items = products_repo.list_by_seller(seller_id)
    rows = [[str(p.product_id), p.name, str(p.price), p.stock] for p in items]
    return select_from_list("Produtos do vendedor:", rows, items)


def menu_customers():
    while True:
        print("\n-- Clientes --")
        print("1) Criar")
        print("2) Listar")
        print("3) Buscar (selecionar da lista)")
        print("4) Atualizar (selecionar)")
        print("5) Deletar (selecionar)")
        print("0) Voltar")
        c = prompt("> ")
        if c == "1":
            name = prompt("Nome: ")
            email = prompt("Email: ")
            cust = customers_repo.create(name, email)
            print("Criado:", cust)
        elif c == "2":
            rows = customers_repo.list()
            print(tabulate([[r.id, r.name, r.email, r.created_at] for r in rows], headers=["id", "nome", "email", "criado_em"]))
        elif c == "3":
            cust = choose_customer()
            print(cust if cust else "Cancelado")
        elif c == "4":
            sel = choose_customer()
            if not sel:
                print("Cancelado")
                continue
            name = prompt("Nome (enter para manter): ") or None
            email = prompt("Email (enter para manter): ") or None
            ok = customers_repo.update(sel.id, name=name, email=email)
            print("OK" if ok else "Não encontrado")
        elif c == "5":
            sel = choose_customer()
            if not sel:
                print("Cancelado")
                continue
            customers_repo.delete(sel.id)
            print("Deletado")
        elif c == "0":
            break


def menu_sellers():
    while True:
        print("\n-- Vendedores --")
        print("1) Criar")
        print("2) Listar")
        print("3) Buscar (selecionar da lista)")
        print("4) Atualizar (selecionar)")
        print("5) Deletar (selecionar)")
        print("0) Voltar")
        c = prompt("> ")
        if c == "1":
            name = prompt("Nome: ")
            email = prompt("Email: ")
            s = sellers_repo.create(name, email)
            print("Criado:", s)
        elif c == "2":
            rows = sellers_repo.list()
            print(tabulate([[r.id, r.name, r.email, r.created_at] for r in rows], headers=["id", "nome", "email", "criado_em"]))
        elif c == "3":
            s = choose_seller()
            print(s if s else "Cancelado")
        elif c == "4":
            sel = choose_seller()
            if not sel:
                print("Cancelado")
                continue
            name = prompt("Nome (enter para manter): ") or None
            email = prompt("Email (enter para manter): ") or None
            ok = sellers_repo.update(sel.id, name=name, email=email)
            print("OK" if ok else "Não encontrado")
        elif c == "5":
            sel = choose_seller()
            if not sel:
                print("Cancelado")
                continue
            sellers_repo.delete(sel.id)
            print("Deletado")
        elif c == "0":
            break


def menu_products():
    while True:
        print("\n-- Produtos --")
        print("1) Criar")
        print("2) Listar por vendedor")
        print("3) Buscar por ID")
        print("4) Atualizar")
        print("5) Deletar")
        print("0) Voltar")
        c = prompt("> ")
        if c == "1":
            seller = choose_seller()
            if not seller:
                print("Cancelado")
                continue
            name = prompt("Nome: ")
            description = prompt("Descrição: ")
            price = Decimal(prompt("Preço (ex 99.90): "))
            stock = int(prompt("Estoque: "))
            p = products_repo.create(seller.id, name, description, price, stock)
            print("Criado:", p)
        elif c == "2":
            seller = choose_seller()
            if not seller:
                print("Cancelado")
                continue
            rows = products_repo.list_by_seller(seller.id)
            print(tabulate([[r.product_id, r.name, r.price, r.stock] for r in rows], headers=["produto_id", "nome", "preço", "estoque"]))
        elif c == "3":
            seller = choose_seller()
            if not seller:
                print("Cancelado")
                continue
            prod = choose_product_for_seller(seller.id)
            if not prod:
                print("Cancelado")
                continue
            p = products_repo.get(prod.product_id)
            print(p)
        elif c == "4":
            seller = choose_seller()
            if not seller:
                print("Cancelado")
                continue
            prod = choose_product_for_seller(seller.id)
            if not prod:
                print("Cancelado")
                continue
            name = input("Nome (enter para manter): ").strip() or None
            description = input("Descrição (enter para manter): ").strip() or None
            price_s = input("Preço (enter para manter): ").strip()
            stock_s = input("Estoque (enter para manter): ").strip()
            price = Decimal(price_s) if price_s else None
            stock = int(stock_s) if stock_s else None
            ok = products_repo.update(prod.product_id, name=name, description=description, price=price, stock=stock)
            print("OK" if ok else "Não encontrado")
        elif c == "5":
            seller = choose_seller()
            if not seller:
                print("Cancelado")
                continue
            prod = choose_product_for_seller(seller.id)
            if not prod:
                print("Cancelado")
                continue
            ok = products_repo.delete(prod.product_id)
            print("Deletado" if ok else "Não encontrado")
        elif c == "0":
            break


def menu_purchases():
    while True:
        print("\n-- Compras --")
        print("1) Efetuar compra")
        print("2) Listar compras de um cliente")
        print("0) Voltar")
        c = prompt("> ")
        if c == "1":
            cust = choose_customer()
            if not cust:
                print("Cancelado")
                continue
            items = []  # lista de (product_id, qty)
            while True:
                if items:
                    print("\nItens atuais:")
                    print(tabulate([[i+1, str(pid), q] for i, (pid, q) in enumerate(items)], headers=["#", "product_id", "qty"]))
                print("\nAções:")
                print("1) Adicionar item")
                print("2) Finalizar compra")
                print("3) Cancelar")
                act = prompt("> ")
                if act == "1":
                    seller = choose_seller()
                    if not seller:
                        continue
                    prod = choose_product_for_seller(seller.id)
                    if not prod:
                        continue
                    try:
                        qty = int(prompt("Quantidade: "))
                        if qty <= 0:
                            print("Quantidade deve ser > 0")
                            continue
                    except Exception:
                        print("Quantidade inválida")
                        continue
                    items.append((prod.product_id, qty))
                elif act == "2":
                    if not items:
                        print("Nenhum item adicionado. Compra cancelada.")
                        break
                    try:
                        purchase_id = purchases_svc.place_order(cust.id, items)
                        print("\nCompra finalizada! purchase_id:", purchase_id)
                        # Mostrar resumo da compra a partir do banco
                        rec = purchases_svc.get_by_id(purchase_id)
                        if rec:
                            def _fmt(i):
                                if isinstance(i, dict):
                                    pid = i.get('product_id'); qty = i.get('quantity'); pr = i.get('price')
                                    return [str(pid), qty, str(pr), str((pr or 0) * (qty or 0))]
                                pid = getattr(i, 'product_id', None); qty = getattr(i, 'quantity', None); pr = getattr(i, 'price', None)
                                if pid is not None and qty is not None:
                                    try:
                                        subtotal = (pr or 0) * (qty or 0)
                                    except Exception:
                                        subtotal = ''
                                    return [str(pid), qty, str(pr), str(subtotal)]
                                try:
                                    pid, qty, pr = i[0], i[1], i[2] if len(i) > 2 else None
                                    return [str(pid), qty, str(pr), str((pr or 0) * (qty or 0))]
                                except Exception:
                                    return [str(i), '', '', '']
                            items_rows = [_fmt(i) for i in (getattr(rec, 'items', []) or [])]
                            print(tabulate(items_rows, headers=["product_id", "qty", "price", "subtotal"]))
                            print("Total:", getattr(rec, 'total', ''))
                        else:
                            print("(Não foi possível ler a compra recém-criada)")
                    except Exception as e:
                        # Print richer error info to help diagnose issues
                        try:
                            import traceback
                            print("Erro:", repr(e))
                            traceback.print_exc()
                        except Exception:
                            print("Erro:", e)
                    break  # voltar ao menu de Compras
                elif act == "3":
                    print("Compra cancelada.")
                    break
                else:
                    print("Opção inválida")
        elif c == "2":
            cust = choose_customer()
            if not cust:
                print("Cancelado")
                continue
            rows = purchases_svc.list_by_customer(cust.id)
            # format items + fetch product names
            table = []
            name_cache = {}
            for r in rows:
                # Helpers to extract product_id and quantity from item
                def _pid(i):
                    if isinstance(i, dict):
                        return i.get('product_id')
                    v = getattr(i, 'product_id', None)
                    if v is not None:
                        return v
                    try:
                        return i[0]
                    except Exception:
                        return None
                def _qty(i):
                    if isinstance(i, dict):
                        return i.get('quantity')
                    v = getattr(i, 'quantity', None)
                    if v is not None:
                        return v
                    try:
                        return i[1]
                    except Exception:
                        return None
                def _fmt(i):
                    pid = _pid(i)
                    qty = _qty(i)
                    return f"{pid}:{qty}x"

                item_list = (getattr(r, 'items', []) or [])
                items = ", ".join([_fmt(i) for i in item_list])
                # Resolve product names for display right after purchase_id
                names = []
                for i in item_list:
                    pid = _pid(i)
                    if not pid:
                        continue
                    if pid in name_cache:
                        names.append(name_cache[pid])
                    else:
                        prod = products_repo.get(pid)
                        nm = prod.name if prod else "?"
                        name_cache[pid] = nm
                        names.append(nm)
                display_names = ", ".join(names) if names else ""
                table.append([r.purchase_id, display_names, r.purchase_time, str(r.total), items])
            if not table:
                print("Nenhuma compra encontrada para este cliente.")
            else:
                print(tabulate(table, headers=["purchase_id", "produto(s)", "quando", "total", "itens"]))
        elif c == "0":
            break


def menu_favorites():
    while True:
        print("\n-- Favoritos --")
        print("1) Adicionar favorito")
        print("2) Remover favorito")
        print("3) Listar favoritos do cliente")
        print("0) Voltar")
        c = prompt("> ")
        if c == "1":
            cust = choose_customer()
            if not cust:
                print("Cancelado")
                continue
            seller = choose_seller()
            if not seller:
                print("Cancelado")
                continue
            prod = choose_product_for_seller(seller.id)
            if not prod:
                print("Cancelado")
                continue
            favorites_svc.add_favorite(cust.id, prod.product_id)
            print("Adicionado")
        elif c == "2":
            cust = choose_customer()
            if not cust:
                print("Cancelado")
                continue
            # escolher entre os favoritos existentes
            favs = favorites_svc.list_favorites(cust.id)
            if not favs:
                print("Cliente sem favoritos.")
                continue
            rows = [[str(f["product_id"]), f.get("product", {}).get("name"), f.get("added_at")] for f in favs]
            sel = select_from_list("Favoritos:", rows, favs)
            if not sel:
                print("Cancelado")
                continue
            favorites_svc.remove_favorite(cust.id, sel["product_id"])
            print("Removido")
        elif c == "3":
            cust = choose_customer()
            if not cust:
                print("Cancelado")
                continue
            favs = favorites_svc.list_favorites(cust.id)
            table = []
            for f in favs:
                p = f.get("product") or {}
                table.append([f["product_id"], p.get("name"), p.get("price"), p.get("seller_id"), f["added_at"]])
            print(tabulate(table, headers=["produto_id", "nome", "preço", "vendedor_id", "adicionado_em"]))
        elif c == "0":
            break


if __name__ == "__main__":
    main_menu()
