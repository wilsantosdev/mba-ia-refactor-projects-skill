from flask import Blueprint, request, jsonify
from controllers import task_controller

task_bp = Blueprint("tasks", __name__)


@task_bp.route("/tasks", methods=["GET"])
def get_tasks():
    payload, status_code = task_controller.list_tasks()
    return jsonify(payload), status_code


@task_bp.route("/tasks/<int:task_id>", methods=["GET"])
def get_task(task_id: int):
    payload, status_code = task_controller.get_task(task_id)
    return jsonify(payload), status_code


@task_bp.route("/tasks", methods=["POST"])
def create_task():
    payload, status_code = task_controller.create_task(request.get_json(silent=True))
    return jsonify(payload), status_code


@task_bp.route("/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id: int):
    payload, status_code = task_controller.update_task(task_id, request.get_json(silent=True))
    return jsonify(payload), status_code


@task_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id: int):
    payload, status_code = task_controller.delete_task(task_id)
    return jsonify(payload), status_code


@task_bp.route("/tasks/search", methods=["GET"])
def search_tasks():
    payload, status_code = task_controller.search_tasks(request.args)
    return jsonify(payload), status_code


@task_bp.route("/tasks/stats", methods=["GET"])
def task_stats():
    payload, status_code = task_controller.get_task_stats()
    return jsonify(payload), status_code
