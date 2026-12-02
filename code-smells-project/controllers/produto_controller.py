from flask import request, jsonify
from config.settings import Config
from models import produto_model


def _validar_payload_produto(dados: dict | None, validar_categoria: bool = True) -> tuple[dict | None, str | None]:
    if not dados:
        return None, "Dados inválidos"
    if "nome" not in dados:
        return None, "Nome é obrigatório"
    if "preco" not in dados:
        return None, "Preço é obrigatório"
    if "estoque" not in dados:
        return None, "Estoque é obrigatório"

    nome = str(dados["nome"]).strip()
    descricao = str(dados.get("descricao", ""))
    preco = float(dados["preco"])
    estoque = int(dados["estoque"])
    categoria = str(dados.get("categoria", "geral"))

    if preco < 0:
        return None, "Preço não pode ser negativo"
    if estoque < 0:
        return None, "Estoque não pode ser negativo"
    if len(nome) < Config.MIN_NOME_PRODUTO_LEN:
        return None, "Nome muito curto"
    if len(nome) > Config.MAX_NOME_PRODUTO_LEN:
        return None, "Nome muito longo"
    if validar_categoria and categoria not in Config.CATEGORIAS_VALIDAS:
        return None, f"Categoria inválida. Válidas: {list(Config.CATEGORIAS_VALIDAS)}"

    return {
        "nome": nome,
        "descricao": descricao,
        "preco": preco,
        "estoque": estoque,
        "categoria": categoria,
    }, None


def listar_produtos():
    produtos = produto_model.get_todos_produtos()
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(produto_id: int):
    produto = produto_model.get_produto_por_id(produto_id)
    if produto:
        return jsonify({"dados": produto, "sucesso": True}), 200
    return jsonify({"erro": "Produto não encontrado", "sucesso": False}), 404


def criar_produto():
    dados = request.get_json(silent=True)
    validado, erro = _validar_payload_produto(dados, validar_categoria=True)
    if erro:
        return jsonify({"erro": erro}), 400

    novo_id = produto_model.criar_produto(
        validado["nome"],
        validado["descricao"],
        validado["preco"],
        validado["estoque"],
        validado["categoria"],
    )
    return jsonify({"dados": {"id": novo_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(produto_id: int):
    produto_existente = produto_model.get_produto_por_id(produto_id)
    if not produto_existente:
        return jsonify({"erro": "Produto não encontrado"}), 404

    dados = request.get_json(silent=True)
    validado, erro = _validar_payload_produto(dados, validar_categoria=True)
    if erro:
        return jsonify({"erro": erro}), 400

    produto_model.atualizar_produto(
        produto_id,
        validado["nome"],
        validado["descricao"],
        validado["preco"],
        validado["estoque"],
        validado["categoria"],
    )
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(produto_id: int):
    produto = produto_model.get_produto_por_id(produto_id)
    if not produto:
        return jsonify({"erro": "Produto não encontrado"}), 404

    produto_model.deletar_produto(produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200


def buscar_produtos():
    termo = request.args.get("q", "")
    categoria = request.args.get("categoria", None)
    preco_min_raw = request.args.get("preco_min", None)
    preco_max_raw = request.args.get("preco_max", None)

    try:
        preco_min = float(preco_min_raw) if preco_min_raw else None
        preco_max = float(preco_max_raw) if preco_max_raw else None
    except ValueError:
        return jsonify({"erro": "Parâmetros de preço inválidos"}), 400

    resultados = produto_model.buscar_produtos(termo, categoria, preco_min, preco_max)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200
