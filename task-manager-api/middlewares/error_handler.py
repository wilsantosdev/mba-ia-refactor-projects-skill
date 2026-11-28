from flask import Flask, jsonify
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException
from database import db


def register_error_handlers(app: Flask) -> None:
    """Registers centralized HTTP, validation, and database error handlers."""

    @app.errorhandler(ValueError)
    def handle_value_error(err: ValueError):
        return jsonify({"error": str(err)}), 400

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return jsonify({"error": err.description}), err.code

    @app.errorhandler(SQLAlchemyError)
    def handle_sqlalchemy_error(err: SQLAlchemyError):
        db.session.rollback()
        app.logger.exception("Database error in task-manager-api: %s", err)
        return jsonify({"error": "Erro de banco de dados"}), 500

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        db.session.rollback()
        app.logger.exception("Unhandled error in task-manager-api: %s", err)
        return jsonify({"error": "Erro interno"}), 500
