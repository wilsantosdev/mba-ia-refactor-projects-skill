from flask import Blueprint, request, jsonify
from controllers import user_controller

user_bp = Blueprint("users", __name__)


@user_bp.route("/users", methods=["GET"])
def get_users():
    payload, status_code = user_controller.list_users()
    return jsonify(payload), status_code


@user_bp.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id: int):
    payload, status_code = user_controller.get_user(user_id)
    return jsonify(payload), status_code


@user_bp.route("/users", methods=["POST"])
def create_user():
    payload, status_code = user_controller.create_user(request.get_json(silent=True))
    return jsonify(payload), status_code


@user_bp.route("/users/<int:user_id>", methods=["PUT"])
def update_user(user_id: int):
    payload, status_code = user_controller.update_user(user_id, request.get_json(silent=True))
    return jsonify(payload), status_code


@user_bp.route("/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id: int):
    payload, status_code = user_controller.delete_user(user_id)
    return jsonify(payload), status_code


@user_bp.route("/users/<int:user_id>/tasks", methods=["GET"])
def get_user_tasks(user_id: int):
    payload, status_code = user_controller.get_user_tasks(user_id)
    return jsonify(payload), status_code


@user_bp.route("/login", methods=["POST"])
def login():
    payload, status_code = user_controller.login(request.get_json(silent=True))
    return jsonify(payload), status_code
