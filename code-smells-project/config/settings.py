import os


class Config:
    """Centralized configuration loaded from environment variables."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-secret-key-change-in-production")
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    HOST = os.environ.get("FLASK_HOST", "0.0.0.0")
    PORT = int(os.environ.get("FLASK_PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    APP_VERSION = "1.0.0"

    # Domain constants (eliminating magic numbers and hardcoded inline lists)
    MIN_NOME_PRODUTO_LEN = 2
    MAX_NOME_PRODUTO_LEN = 200

    CATEGORIAS_VALIDAS = (
        "informatica",
        "moveis",
        "vestuario",
        "geral",
        "eletronicos",
        "livros",
    )

    STATUS_PEDIDO_VALIDOS = (
        "pendente",
        "aprovado",
        "enviado",
        "entregue",
        "cancelado",
    )

    # Discount tiers: (minimum_revenue_exclusive, discount_rate)
    DESCONTO_FAIXAS = (
        (10000.0, 0.10),
        (5000.0, 0.05),
        (1000.0, 0.02),
    )
