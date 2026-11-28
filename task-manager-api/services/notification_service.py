import smtplib
from config.settings import Config
from utils.helpers import utc_now


class NotificationService:
    """Notification service loaded from environment configuration instead of hardcoded credentials."""

    def __init__(self):
        self.notifications: list[dict] = []
        self.email_host = Config.SMTP_HOST
        self.email_port = Config.SMTP_PORT
        self.email_user = Config.SMTP_USER
        self.email_password = Config.SMTP_PASSWORD

    def send_email(self, to: str, subject: str, body: str) -> bool:
        if not self.email_user or not self.email_password:
            return False
        try:
            server = smtplib.SMTP(self.email_host, self.email_port)
            server.starttls()
            server.login(self.email_user, self.email_password)
            message = f"Subject: {subject}\n\n{body}"
            server.sendmail(self.email_user, to, message)
            server.quit()
            return True
        except smtplib.SMTPException:
            return False

    def notify_task_assigned(self, user, task) -> None:
        subject = f"Nova task atribuída: {task.title}"
        body = (
            f"Olá {user.name},\n\n"
            f"A task '{task.title}' foi atribuída a você.\n\n"
            f"Prioridade: {task.priority}\nStatus: {task.status}"
        )
        self.send_email(user.email, subject, body)
        self.notifications.append({
            "type": "task_assigned",
            "user_id": user.id,
            "task_id": task.id,
            "timestamp": utc_now(),
        })

    def notify_task_overdue(self, user, task) -> None:
        subject = f"Task atrasada: {task.title}"
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        self.send_email(user.email, subject, body)

    def get_notifications(self, user_id: int) -> list[dict]:
        return [n for n in self.notifications if n["user_id"] == user_id]
