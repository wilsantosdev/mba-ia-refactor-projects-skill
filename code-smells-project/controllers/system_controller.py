from flask import jsonify
from config.settings import Config
from models import produto_model, usuario_model, pedido_model


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": Config.APP_VERSION,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    }), 200


def health_check():
    """Returns database health and aggregate counts without exposing secret keys or internal paths."""
    produtos = produto_model.count_produtos()
    usuarios = usuario_model.count_usuarios()
    pedidos = pedido_model.count_pedidos()

    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": {
            "produtos": produtos,
            "usuarios": usuarios,
            "pedidos": pedidos,
        },
        "versao": Config.APP_VERSION,
    }), 200


def reset_database():
    pedido_model.reset_all_tables()
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200
