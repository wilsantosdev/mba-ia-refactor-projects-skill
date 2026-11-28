from werkzeug.security import generate_password_hash, check_password_hash
from config.database import get_db


def _row_to_usuario_publico(row) -> dict:
    """Serializes user record omitting password hash."""
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def _verify_password(stored_password: str, provided_password: str) -> bool:
    """Verifies hashed passwords while maintaining fallback for legacy plaintext rows in existing DBs."""
    if not stored_password:
        return False
    if stored_password.startswith(("scrypt:", "pbkdf2:")):
        return check_password_hash(stored_password, provided_password)
    return stored_password == provided_password


def get_todos_usuarios() -> list[dict]:
    cursor = get_db().cursor()
    cursor.execute("SELECT id, nome, email, tipo, criado_em FROM usuarios")
    return [_row_to_usuario_publico(row) for row in cursor.fetchall()]


def get_usuario_por_id(usuario_id: int) -> dict | None:
    cursor = get_db().cursor()
    cursor.execute(
        "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?",
        (usuario_id,),
    )
    row = cursor.fetchone()
    return _row_to_usuario_publico(row) if row else None


def login_usuario(email: str, senha: str) -> dict | None:
    cursor = get_db().cursor()
    cursor.execute(
        "SELECT id, nome, email, senha, tipo FROM usuarios WHERE email = ?",
        (email,),
    )
    row = cursor.fetchone()
    if row and _verify_password(row["senha"], senha):
        return {
            "id": row["id"],
            "nome": row["nome"],
            "email": row["email"],
            "tipo": row["tipo"],
        }
    return None


def criar_usuario(nome: str, email: str, senha: str, tipo: str = "cliente") -> int:
    db = get_db()
    cursor = db.cursor()
    senha_hash = generate_password_hash(senha)
    cursor.execute(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        (nome, email, senha_hash, tipo),
    )
    db.commit()
    return cursor.lastrowid


def count_usuarios() -> int:
    cursor = get_db().cursor()
    cursor.execute("SELECT COUNT(*) FROM usuarios")
    return cursor.fetchone()[0]
