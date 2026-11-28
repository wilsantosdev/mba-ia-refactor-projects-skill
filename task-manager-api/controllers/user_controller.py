import hmac
import hashlib
from sqlalchemy import func
from config.settings import Config
from database import db
from models.user import User
from models.task import Task
from utils.helpers import validate_email, format_date


def _generate_auth_token(user_id: int) -> str:
    signature = hmac.new(
        Config.SECRET_KEY.encode(),
        f"user:{user_id}".encode(),
        hashlib.sha256,
    ).hexdigest()[:24]
    return f"token-{user_id}-{signature}"


def list_users() -> tuple[list[dict], int]:
    """Lists all users with their task counts in a single SQL LEFT OUTER JOIN + GROUP BY query."""
    rows = (
        db.session.query(User, func.count(Task.id).label("task_count"))
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id)
        .order_by(User.id)
        .all()
    )
    result = []
    for user, task_count in rows:
        user_data = user.to_dict()
        user_data["task_count"] = int(task_count or 0)
        result.append(user_data)
    return result, 200


def get_user(user_id: int) -> tuple[dict, int]:
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "Usuário não encontrado"}, 404

    data = user.to_dict()
    tasks = Task.query.filter_by(user_id=user_id).all()
    data["tasks"] = [t.to_dict() for t in tasks]
    return data, 200


def create_user(data: dict | None) -> tuple[dict, int]:
    if not data:
        return {"error": "Dados inválidos"}, 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    role = data.get("role", "user")

    if not name:
        return {"error": "Nome é obrigatório"}, 400
    if not email:
        return {"error": "Email é obrigatório"}, 400
    if not password:
        return {"error": "Senha é obrigatória"}, 400

    if not validate_email(email):
        return {"error": "Email inválido"}, 400

    if len(password) < Config.MIN_PASSWORD_LENGTH:
        return {"error": "Senha deve ter no mínimo 4 caracteres"}, 400

    existing = User.query.filter_by(email=email).first()
    if existing:
        return {"error": "Email já cadastrado"}, 409

    if role not in Config.VALID_ROLES:
        return {"error": "Role inválido"}, 400

    user = User()
    user.name = name
    user.email = email
    user.set_password(password)
    user.role = role

    db.session.add(user)
    db.session.commit()
    return user.to_dict(), 201


def update_user(user_id: int, data: dict | None) -> tuple[dict, int]:
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "Usuário não encontrado"}, 404

    if not data:
        return {"error": "Dados inválidos"}, 400

    if "name" in data:
        user.name = data["name"]

    if "email" in data:
        if not validate_email(data["email"]):
            return {"error": "Email inválido"}, 400
        existing = User.query.filter_by(email=data["email"]).first()
        if existing and existing.id != user_id:
            return {"error": "Email já cadastrado"}, 409
        user.email = data["email"]

    if "password" in data:
        if len(data["password"]) < Config.MIN_PASSWORD_LENGTH:
            return {"error": "Senha muito curta"}, 400
        user.set_password(data["password"])

    if "role" in data:
        if data["role"] not in Config.VALID_ROLES:
            return {"error": "Role inválido"}, 400
        user.role = data["role"]

    if "active" in data:
        user.active = bool(data["active"])

    db.session.commit()
    return user.to_dict(), 200


def delete_user(user_id: int) -> tuple[dict, int]:
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "Usuário não encontrado"}, 404

    Task.query.filter_by(user_id=user_id).delete()
    db.session.delete(user)
    db.session.commit()
    return {"message": "Usuário deletado com sucesso"}, 200


def get_user_tasks(user_id: int) -> tuple[list[dict] | dict, int]:
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "Usuário não encontrado"}, 404

    tasks = Task.query.filter_by(user_id=user_id).all()
    result = [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "status": t.status,
            "priority": t.priority,
            "created_at": format_date(t.created_at),
            "due_date": format_date(t.due_date),
            "overdue": t.is_overdue(),
        }
        for t in tasks
    ]
    return result, 200


def login(data: dict | None) -> tuple[dict, int]:
    if not data:
        return {"error": "Dados inválidos"}, 400

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return {"error": "Email e senha são obrigatórios"}, 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return {"error": "Credenciais inválidas"}, 401

    if not user.active:
        return {"error": "Usuário inativo"}, 403

    return {
        "message": "Login realizado com sucesso",
        "user": user.to_dict(),
        "token": _generate_auth_token(user.id),
    }, 200
