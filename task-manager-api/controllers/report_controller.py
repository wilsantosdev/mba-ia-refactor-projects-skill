from datetime import timedelta
from sqlalchemy import func, case
from config.settings import Config
from database import db
from models.task import Task
from models.user import User
from models.category import Category
from utils.helpers import utc_now, format_date, calculate_percentage


def summary_report() -> tuple[dict, int]:
    """Generates the executive summary report using aggregated SQL queries instead of N+1 loops."""
    now = utc_now()
    seven_days_ago = now - timedelta(days=Config.RECENT_ACTIVITY_DAYS)

    task_agg = db.session.query(
        func.count(Task.id).label("total_tasks"),
        func.coalesce(func.sum(case((Task.status == "pending", 1), else_=0)), 0).label("pending"),
        func.coalesce(func.sum(case((Task.status == "in_progress", 1), else_=0)), 0).label("in_progress"),
        func.coalesce(func.sum(case((Task.status == "done", 1), else_=0)), 0).label("done"),
        func.coalesce(func.sum(case((Task.status == "cancelled", 1), else_=0)), 0).label("cancelled"),
        func.coalesce(func.sum(case((Task.priority == 1, 1), else_=0)), 0).label("p1"),
        func.coalesce(func.sum(case((Task.priority == 2, 1), else_=0)), 0).label("p2"),
        func.coalesce(func.sum(case((Task.priority == 3, 1), else_=0)), 0).label("p3"),
        func.coalesce(func.sum(case((Task.priority == 4, 1), else_=0)), 0).label("p4"),
        func.coalesce(func.sum(case((Task.priority == 5, 1), else_=0)), 0).label("p5"),
        func.coalesce(func.sum(case((Task.created_at >= seven_days_ago, 1), else_=0)), 0).label("recent_tasks"),
        func.coalesce(
            func.sum(
                case(
                    (db.and_(Task.status == "done", Task.updated_at >= seven_days_ago), 1),
                    else_=0,
                )
            ),
            0,
        ).label("recent_done"),
    ).one()

    total_users = db.session.query(func.count(User.id)).scalar() or 0
    total_categories = db.session.query(func.count(Category.id)).scalar() or 0

    overdue_tasks = Task.query.filter(
        Task.due_date.isnot(None),
        Task.due_date < now,
        Task.status.notin_(Config.TERMINAL_STATUSES),
    ).all()

    overdue_list = [
        {
            "id": t.id,
            "title": t.title,
            "due_date": format_date(t.due_date),
            "days_overdue": (now - t.due_date).days,
        }
        for t in overdue_tasks
    ]

    user_rows = (
        db.session.query(
            User.id,
            User.name,
            func.count(Task.id).label("total"),
            func.coalesce(func.sum(case((Task.status == "done", 1), else_=0)), 0).label("completed"),
        )
        .outerjoin(Task, Task.user_id == User.id)
        .group_by(User.id, User.name)
        .order_by(User.id)
        .all()
    )

    user_stats = []
    for row in user_rows:
        total = int(row.total or 0)
        completed = int(row.completed or 0)
        user_stats.append({
            "user_id": row.id,
            "user_name": row.name,
            "total_tasks": total,
            "completed_tasks": completed,
            "completion_rate": calculate_percentage(completed, total),
        })

    report = {
        "generated_at": format_date(now),
        "overview": {
            "total_tasks": int(task_agg.total_tasks or 0),
            "total_users": int(total_users),
            "total_categories": int(total_categories),
        },
        "tasks_by_status": {
            "pending": int(task_agg.pending or 0),
            "in_progress": int(task_agg.in_progress or 0),
            "done": int(task_agg.done or 0),
            "cancelled": int(task_agg.cancelled or 0),
        },
        "tasks_by_priority": {
            "critical": int(task_agg.p1 or 0),
            "high": int(task_agg.p2 or 0),
            "medium": int(task_agg.p3 or 0),
            "low": int(task_agg.p4 or 0),
            "minimal": int(task_agg.p5 or 0),
        },
        "overdue": {
            "count": len(overdue_list),
            "tasks": overdue_list,
        },
        "recent_activity": {
            "tasks_created_last_7_days": int(task_agg.recent_tasks or 0),
            "tasks_completed_last_7_days": int(task_agg.recent_done or 0),
        },
        "user_productivity": user_stats,
    }
    return report, 200


def user_report(user_id: int) -> tuple[dict, int]:
    user = db.session.get(User, user_id)
    if not user:
        return {"error": "Usuário não encontrado"}, 404

    now = utc_now()
    agg = (
        db.session.query(
            func.count(Task.id).label("total"),
            func.coalesce(func.sum(case((Task.status == "done", 1), else_=0)), 0).label("done"),
            func.coalesce(func.sum(case((Task.status == "pending", 1), else_=0)), 0).label("pending"),
            func.coalesce(func.sum(case((Task.status == "in_progress", 1), else_=0)), 0).label("in_progress"),
            func.coalesce(func.sum(case((Task.status == "cancelled", 1), else_=0)), 0).label("cancelled"),
            func.coalesce(
                func.sum(case((Task.priority <= Config.HIGH_PRIORITY_THRESHOLD, 1), else_=0)),
                0,
            ).label("high_priority"),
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
        )
        .filter(Task.user_id == user_id)
        .one()
    )

    total = int(agg.total or 0)
    done = int(agg.done or 0)

    report = {
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
        },
        "statistics": {
            "total_tasks": total,
            "done": done,
            "pending": int(agg.pending or 0),
            "in_progress": int(agg.in_progress or 0),
            "cancelled": int(agg.cancelled or 0),
            "overdue": int(agg.overdue or 0),
            "high_priority": int(agg.high_priority or 0),
            "completion_rate": calculate_percentage(done, total),
        },
    }
    return report, 200


def list_categories() -> tuple[list[dict], int]:
    """Lists categories with task counts in a single SQL LEFT OUTER JOIN + GROUP BY query."""
    rows = (
        db.session.query(Category, func.count(Task.id).label("task_count"))
        .outerjoin(Task, Task.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.id)
        .all()
    )
    result = []
    for category, task_count in rows:
        cat_data = category.to_dict()
        cat_data["task_count"] = int(task_count or 0)
        result.append(cat_data)
    return result, 200


def create_category(data: dict | None) -> tuple[dict, int]:
    if not data:
        return {"error": "Dados inválidos"}, 400

    name = data.get("name")
    if not name:
        return {"error": "Nome é obrigatório"}, 400

    category = Category()
    category.name = name
    category.description = data.get("description", "")
    category.color = data.get("color", Config.DEFAULT_COLOR)

    db.session.add(category)
    db.session.commit()
    return category.to_dict(), 201


def update_category(cat_id: int, data: dict | None) -> tuple[dict, int]:
    cat = db.session.get(Category, cat_id)
    if not cat:
        return {"error": "Categoria não encontrada"}, 404

    if not data:
        return {"error": "Dados inválidos"}, 400

    if "name" in data:
        cat.name = data["name"]
    if "description" in data:
        cat.description = data["description"]
    if "color" in data:
        cat.color = data["color"]

    db.session.commit()
    return cat.to_dict(), 200


def delete_category(cat_id: int) -> tuple[dict, int]:
    cat = db.session.get(Category, cat_id)
    if not cat:
        return {"error": "Categoria não encontrada"}, 404

    Task.query.filter_by(category_id=cat_id).update({"category_id": None})
    db.session.delete(cat)
    db.session.commit()
    return {"message": "Categoria deletada"}, 200
