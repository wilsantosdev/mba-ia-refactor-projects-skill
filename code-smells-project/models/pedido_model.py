from config.database import get_db


def criar_pedido(usuario_id: int, itens: list[dict]) -> dict:
    """Validates product availability and creates order + items atomically."""
    db = get_db()
    cursor = db.cursor()

    total = 0.0
    itens_validados: list[tuple[int, int, float]] = []

    for item in itens:
        produto_id = item.get("produto_id")
        quantidade = item.get("quantidade", 0)
        if not produto_id or quantidade <= 0:
            return {"erro": "Item de pedido inválido"}

        cursor.execute(
            "SELECT id, nome, preco, estoque FROM produtos WHERE id = ?",
            (produto_id,),
        )
        produto = cursor.fetchone()
        if produto is None:
            return {"erro": f"Produto {produto_id} não encontrado"}
        if produto["estoque"] < quantidade:
            return {"erro": f"Estoque insuficiente para {produto['nome']}"}

        preco_unitario = float(produto["preco"])
        total += preco_unitario * quantidade
        itens_validados.append((produto_id, quantidade, preco_unitario))

    try:
        cursor.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (usuario_id, total),
        )
        pedido_id = cursor.lastrowid

        for produto_id, quantidade, preco_unitario in itens_validados:
            cursor.execute(
                """
                INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario)
                VALUES (?, ?, ?, ?)
                """,
                (pedido_id, produto_id, quantidade, preco_unitario),
            )
            cursor.execute(
                "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
                (quantidade, produto_id),
            )

        db.commit()
        return {"pedido_id": pedido_id, "total": round(total, 2)}
    except Exception:
        db.rollback()
        raise


def _listar_pedidos_com_itens(usuario_id: int | None = None) -> list[dict]:
    """Fetches orders and their items in a single LEFT JOIN query (eliminating N+1 queries)."""
    cursor = get_db().cursor()
    query = """
        SELECT
            p.id AS pedido_id,
            p.usuario_id,
            p.status,
            p.total,
            p.criado_em,
            ip.id AS item_id,
            ip.produto_id,
            ip.quantidade,
            ip.preco_unitario,
            pr.nome AS produto_nome
        FROM pedidos p
        LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
        LEFT JOIN produtos pr ON pr.id = ip.produto_id
    """
    params: tuple = ()
    if usuario_id is not None:
        query += " WHERE p.usuario_id = ?"
        params = (usuario_id,)

    query += " ORDER BY p.id ASC, ip.id ASC"
    cursor.execute(query, params)

    pedidos_map: dict[int, dict] = {}
    for row in cursor.fetchall():
        pid = row["pedido_id"]
        if pid not in pedidos_map:
            pedidos_map[pid] = {
                "id": pid,
                "usuario_id": row["usuario_id"],
                "status": row["status"],
                "total": row["total"],
                "criado_em": row["criado_em"],
                "itens": [],
            }
        if row["item_id"] is not None:
            pedidos_map[pid]["itens"].append({
                "produto_id": row["produto_id"],
                "produto_nome": row["produto_nome"] if row["produto_nome"] else "Desconhecido",
                "quantidade": row["quantidade"],
                "preco_unitario": row["preco_unitario"],
            })

    return list(pedidos_map.values())


def get_pedidos_usuario(usuario_id: int) -> list[dict]:
    return _listar_pedidos_com_itens(usuario_id=usuario_id)


def get_todos_pedidos() -> list[dict]:
    return _listar_pedidos_com_itens(usuario_id=None)


def atualizar_status_pedido(pedido_id: int, novo_status: str) -> bool:
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "UPDATE pedidos SET status = ? WHERE id = ?",
        (novo_status, pedido_id),
    )
    db.commit()
    return cursor.rowcount > 0


def obter_metricas_vendas() -> dict:
    """Aggregates all order sales metrics in a single SQL query."""
    cursor = get_db().cursor()
    cursor.execute("""
        SELECT
            COUNT(*) AS total_pedidos,
            COALESCE(SUM(total), 0) AS faturamento,
            COALESCE(SUM(CASE WHEN status = 'pendente' THEN 1 ELSE 0 END), 0) AS pendentes,
            COALESCE(SUM(CASE WHEN status = 'aprovado' THEN 1 ELSE 0 END), 0) AS aprovados,
            COALESCE(SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END), 0) AS cancelados
        FROM pedidos
    """)
    row = cursor.fetchone()
    return {
        "total_pedidos": row["total_pedidos"],
        "faturamento": float(row["faturamento"] or 0.0),
        "pedidos_pendentes": row["pendentes"],
        "pedidos_aprovados": row["aprovados"],
        "pedidos_cancelados": row["cancelados"],
    }


def count_pedidos() -> int:
    cursor = get_db().cursor()
    cursor.execute("SELECT COUNT(*) FROM pedidos")
    return cursor.fetchone()[0]


def reset_all_tables() -> None:
    """Resets database tables inside an atomic transaction."""
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM itens_pedido")
    cursor.execute("DELETE FROM pedidos")
    cursor.execute("DELETE FROM produtos")
    cursor.execute("DELETE FROM usuarios")
    db.commit()
