from datetime import datetime
from sqlalchemy import func, case
from sqlalchemy.orm import joinedload
from config.settings import Config
from database import db
from models.task import Task
from models.user import User
from models.category import Category
from utils.helpers import utc_now, normalize_tags, calculate_percentage


def _validate_task_payload(data: dict | None, partial: bool = False) -> tuple[dict | None, str | None, int]:
    if not data:
        return None, "Dados inválidos", 400

    cleaned: dict = {}

    if not partial or "title" in data:
        title = data.get("title")
        if not title:
            return None, "Título é obrigatório", 400
        if len(title) < Config.MIN_TITLE_LENGTH:
            return None, "Título muito curto", 400
        if len(title) > Config.MAX_TITLE_LENGTH:
            return None, "Título muito longo", 400
        cleaned["title"] = title

    if "description" in data or not partial:
        cleaned["description"] = data.get("description", "")

    if "status" in data or not partial:
        status = data.get("status", "pending")
        if status not in Config.VALID_STATUSES:
            return None, "Status inválido", 400
        cleaned["status"] = status

    if "priority" in data or not partial:
        priority = data.get("priority", Config.DEFAULT_PRIORITY)
        if not isinstance(priority, int) or priority < Config.MIN_PRIORITY or priority > Config.MAX_PRIORITY:
            return None, "Prioridade deve ser entre 1 e 5", 400
        cleaned["priority"] = priority

    if "user_id" in data or not partial:
        user_id = data.get("user_id")
        if user_id:
            user = db.session.get(User, user_id)
            if not user:
                return None, "Usuário não encontrado", 404
        cleaned["user_id"] = user_id

    if "category_id" in data or not partial:
        category_id = data.get("category_id")
        if category_id:
            cat = db.session.get(Category, category_id)
            if not cat:
                return None, "Categoria não encontrada", 404
        cleaned["category_id"] = category_id

    if "due_date" in data:
        due_date_raw = data.get("due_date")
        if due_date_raw:
            try:
                cleaned["due_date"] = datetime.strptime(due_date_raw, "%Y-%m-%d")
            except (ValueError, TypeError):
                msg = "Formato de data inválido. Use YYYY-MM-DD" if not partial else "Formato de data inválido"
                return None, msg, 400
        else:
            cleaned["due_date"] = None

    if "tags" in data:
        cleaned["tags"] = normalize_tags(data.get("tags"))

    return cleaned, None, 200


def list_tasks() -> tuple[list[dict], int]:
    """Lists all tasks with eager loading of User and Category (eliminating N+1 queries)."""
    tasks = Task.query.options(joinedload(Task.user), joinedload(Task.category)).all()
    return [t.to_dict(include_overdue=True, include_relations=True) for t in tasks], 200


def get_task(task_id: int) -> tuple[dict, int]:
    task = db.session.get(Task, task_id)
    if not task:
        return {"error": "Task não encontrada"}, 404
    return task.to_dict(include_overdue=True), 200


def create_task(data: dict | None) -> tuple[dict, int]:
    cleaned, error, status_code = _validate_task_payload(data, partial=False)
    if error:
        return {"error": error}, status_code

    task = Task()
    for field, value in cleaned.items():
        setattr(task, field, value)

    db.session.add(task)
    db.session.commit()
    return task.to_dict(), 201


def update_task(task_id: int, data: dict | None) -> tuple[dict, int]:
    task = db.session.get(Task, task_id)
    if not task:
        return {"error": "Task não encontrada"}, 404

    cleaned, error, status_code = _validate_task_payload(data, partial=True)
    if error:
        return {"error": error}, status_code

    for field, value in cleaned.items():
        setattr(task, field, value)
    task.updated_at = utc_now()

    db.session.commit()
    return task.to_dict(), 200


def delete_task(task_id: int) -> tuple[dict, int]:
    task = db.session.get(Task, task_id)
    if not task:
        return {"error": "Task não encontrada"}, 404

    db.session.delete(task)
    db.session.commit()
    return {"message": "Task deletada com sucesso"}, 200


def search_tasks(args: dict) -> tuple[list[dict] | dict, int]:
    query_str = args.get("q", "")
    status = args.get("status", "")
    priority_raw = args.get("priority", "")
    user_id_raw = args.get("user_id", "")

    tasks_query = Task.query

    if query_str:
        tasks_query = tasks_query.filter(
            db.or_(
                Task.title.like(f"%{query_str}%"),
                Task.description.like(f"%{query_str}%"),
            )
        )

    if status:
        tasks_query = tasks_query.filter(Task.status == status)

    if priority_raw:
        try:
            tasks_query = tasks_query.filter(Task.priority == int(priority_raw))
        except ValueError:
            return {"error": "Parâmetro priority inválido"}, 400

    if user_id_raw:
        try:
            tasks_query = tasks_query.filter(Task.user_id == int(user_id_raw))
        except ValueError:
            return {"error": "Parâmetro user_id inválido"}, 400

    results = tasks_query.all()
    return [t.to_dict() for t in results], 200


def get_task_stats() -> tuple[dict, int]:
    """Calculates all task statistics in a single aggregated SQL query."""
    now = utc_now()
    row = db.session.query(
        func.count(Task.id).label("total"),
        func.coalesce(func.sum(case((Task.status == "pending", 1), else_=0)), 0).label("pending"),
        func.coalesce(func.sum(case((Task.status == "in_progress", 1), else_=0)), 0).label("in_progress"),
        func.coalesce(func.sum(case((Task.status == "done", 1), else_=0)), 0).label("done"),
        func.coalesce(func.sum(case((Task.status == "cancelled", 1), else_=0)), 0).label("cancelled"),
        func.coalesce(
            func.sum(
                case(
                    (
                        db.and_(
                            Task.due_date.isnot(None),
                            Task.due_date < now,
                            Task.status.notin_(Config.TERMINAL_STATUSES),
                        ),
                        1,
                    ),
                    else_=0,
                )
            ),
            0,
        ).label("overdue"),
    ).one()

    total = int(row.total or 0)
    done = int(row.done or 0)

    stats = {
        "total": total,
        "pending": int(row.pending or 0),
        "in_progress": int(row.in_progress or 0),
        "done": done,
        "cancelled": int(row.cancelled or 0),
        "overdue": int(row.overdue or 0),
        "completion_rate": calculate_percentage(done, total),
    }
    return stats, 200
