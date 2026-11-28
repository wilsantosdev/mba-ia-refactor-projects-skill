from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException


def register_error_handlers(app: Flask) -> None:
    """Registers centralized error handlers to avoid repetitive try/except blocks in controllers."""

    @app.errorhandler(ValueError)
    def handle_value_error(err: ValueError):
        return jsonify({"erro": str(err), "sucesso": False}), 400

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({"erro": err.description, "sucesso": False}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        app.logger.exception("Unhandled error in code-smells-project: %s", err)
        return jsonify({"erro": "Erro interno do servidor", "sucesso": False}), 500
