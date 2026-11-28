from datetime import datetime, timezone
import re
from config.settings import Config

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+$")


def utc_now() -> datetime:
    """Returns current UTC datetime using non-deprecated timezone-aware API, normalized as naive UTC for SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def format_date(date_obj: datetime | None) -> str | None:
    return str(date_obj) if date_obj else None


def calculate_percentage(part: int | float, total: int | float) -> float:
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def validate_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email))


def sanitize_string(value: str | None) -> str | None:
    return value.strip() if isinstance(value, str) else value


def parse_date(date_string: str) -> datetime | None:
    if not isinstance(date_string, str):
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_string, fmt)
        except ValueError:
            continue
    return None


def is_valid_color(color: str) -> bool:
    return bool(isinstance(color, str) and len(color) == 7 and color.startswith("#"))


def normalize_tags(tags: list[str] | str | None) -> str | None:
    if tags is None:
        return None
    if isinstance(tags, list):
        return ",".join(str(tag).strip() for tag in tags if str(tag).strip())
    return str(tags)


VALID_STATUSES = list(Config.VALID_STATUSES)
VALID_ROLES = list(Config.VALID_ROLES)
MAX_TITLE_LENGTH = Config.MAX_TITLE_LENGTH
MIN_TITLE_LENGTH = Config.MIN_TITLE_LENGTH
MIN_PASSWORD_LENGTH = Config.MIN_PASSWORD_LENGTH
DEFAULT_PRIORITY = Config.DEFAULT_PRIORITY
DEFAULT_COLOR = Config.DEFAULT_COLOR
