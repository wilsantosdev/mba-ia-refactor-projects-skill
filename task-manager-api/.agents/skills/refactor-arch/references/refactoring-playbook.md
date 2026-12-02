# Refactoring Playbook — Before & After Transformations (Phase 3)

This playbook provides **11 concrete code transformation patterns** (exceeding the minimum of 8) to eliminate the anti-patterns detected in Phase 2 across Python/Flask and Node.js/Express.

---

## Pattern 1: SQL Injection → Parameterized Queries

**Before (Vulnerable string concatenation):**
```python
# models.py
def login_usuario(email, senha):
    cursor = get_db().cursor()
    cursor.execute(
        "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"
    )
    return cursor.fetchone()
```

**After (Parameterized query + separated password verification):**
```python
# models/usuario_model.py
def buscar_por_email(email: str):
    cursor = get_db().cursor()
    cursor.execute(
        "SELECT id, nome, email, senha, tipo, criado_em FROM usuarios WHERE email = ?",
        (email,)
    )
    row = cursor.fetchone()
    return dict(row) if row else None
```

---

## Pattern 2: Hardcoded Secrets & Leaked Config → Environment Config Module

**Before (Hardcoded in `app.py`, `utils.js`, `notification_service.py`):**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
```
```javascript
const config = {
    dbPass: "senha_super_secreta_prod_123",
    paymentGatewayKey: "pk_live_1234567890abcdef",
    port: 3000
};
```

**After (Centralized `config/` reading from environment variables):**
```python
# config/settings.py
import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
```
```javascript
// src/config/env.js
module.exports = {
    port: Number(process.env.PORT || 3000),
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || 'pk_test_configured_via_env',
    smtpUser: process.env.SMTP_USER || 'no-reply@fullcycle.com.br',
};
```

---

## Pattern 3: Plaintext / MD5 / Broken Crypto & Password Leakage → Secure Hashing & Safe DTOs

**Before (MD5 or Base64 loop + exposing password in `to_dict()`):**
```python
class User(db.Model):
    def to_dict(self):
        return {'id': self.id, 'email': self.email, 'password': self.password}

    def set_password(self, pwd):
        self.password = hashlib.md5(pwd.encode()).hexdigest()
```
```javascript
function badCrypto(pwd) {
    let hash = "";
    for (let i = 0; i < 10000; i++) {
        hash += Buffer.from(pwd).toString('base64').substring(0, 2);
    }
    return hash.substring(0, 10);
}
```

**After (PBKDF2/Scrypt hashing + password excluded from serialization):**
```python
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, pwd: str):
        self.password = generate_password_hash(pwd)

    def check_password(self, pwd: str) -> bool:
        return check_password_hash(self.password, pwd)
```
```javascript
const crypto = require('crypto');

function hashPassword(password) {
    const salt = crypto.randomBytes(16).toString('hex');
    const derived = crypto.scryptSync(password, salt, 64).toString('hex');
    return `${salt}:${derived}`;
}
```

---

## Pattern 4: N+1 Queries in Loops → SQL `JOIN` & Eager Loading

**Before (3-level nested N+1 queries for orders/courses/tasks):**
```python
# models.py (1 + N + N*M queries)
cursor.execute("SELECT * FROM pedidos")
for row in cursor.fetchall():
    cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in cursor2.fetchall():
        cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
```javascript
// AppManager.js (N+1 callback pyramid)
this.db.all("SELECT * FROM courses", [], (err, courses) => {
    courses.forEach(c => {
        this.db.all("SELECT * FROM enrollments WHERE course_id = ?", [c.id], (err, enrollments) => {
            enrollments.forEach(enr => {
                this.db.get("SELECT name FROM users WHERE id = ?", [enr.user_id], ...);
                this.db.get("SELECT amount, status FROM payments WHERE enrollment_id = ?", [enr.id], ...);
            });
        });
    });
});
```

**After (Single SQL `LEFT JOIN` query grouped in memory in $O(N)$):**
```python
# models/pedido_model.py
query = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           ip.produto_id, ip.quantidade, ip.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = ip.produto_id
    ORDER BY p.id
"""
cursor.execute(query)
```
```javascript
// src/models/reportModel.js
const sql = `
    SELECT c.id AS course_id, c.title AS course_title,
           e.id AS enrollment_id,
           u.name AS student_name,
           p.amount AS paid_amount, p.status AS payment_status
    FROM courses c
    LEFT JOIN enrollments e ON e.course_id = c.id
    LEFT JOIN users u ON u.id = e.user_id
    LEFT JOIN payments p ON p.enrollment_id = e.id
    ORDER BY c.id, e.id
`;
const rows = await db.allAsync(sql);
```

---

## Pattern 5: Callback Hell → Promise Wrapper & `async/await` Controllers

**Before (5-level nested callbacks in `AppManager.js`):**
```javascript
this.db.get("SELECT * FROM courses WHERE id = ?", [cid], (err, course) => {
    this.db.get("SELECT id FROM users WHERE email = ?", [e], (err, user) => {
        this.db.run("INSERT INTO enrollments ...", [userId, cid], function(err) {
            self.db.run("INSERT INTO payments ...", [this.lastID, course.price, status], function(err) {
                self.db.run("INSERT INTO audit_logs ...", [...], (err) => {
                    res.status(200).json({ msg: "Sucesso", enrollment_id: enrId });
                });
            });
        });
    });
});
```

**After (Clean `async/await` Controller delegating to Models):**
```javascript
// src/controllers/checkoutController.js
async function checkout(req, res, next) {
    try {
        const { usr: name, eml: email, pwd: password, c_id: courseId, card } = req.body;
        if (!name || !email || !courseId || !card) {
            return res.status(400).json({ error: 'Bad Request: campos obrigatórios ausentes' });
        }
        const course = await courseModel.findActiveById(courseId);
        if (!course) {
            return res.status(404).json({ error: 'Curso não encontrado' });
        }
        let user = await userModel.findByEmail(email);
        if (!user) {
            user = await userModel.create({ name, email, password: password || '123456' });
        }
        const isApproved = String(card).startsWith(APPROVED_CARD_PREFIX);
        if (!isApproved) {
            return res.status(400).json({ error: 'Pagamento recusado' });
        }
        const enrollmentId = await enrollmentModel.createCheckoutTransaction({
            userId: user.id,
            courseId: course.id,
            courseTitle: course.title,
            amount: course.price,
        });
        return res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
    } catch (err) {
        return next(err);
    }
}
```

---

## Pattern 6: Fat Routes → Thin Routes + Dedicated Controllers

**Before (Route handler directly querying ORM and formatting data in `routes/task_routes.py`):**
```python
@task_bp.route('/tasks', methods=['GET'])
def get_tasks():
    tasks = Task.query.all()
    # 45 lines of manual dict building, overdue checks, and N+1 User/Category lookups
    return jsonify(result), 200
```

**After (Thin Route + Controller + Model Eager Loading):**
```python
# routes/task_routes.py
@task_bp.route('/tasks', methods=['GET'])
def get_tasks():
    tasks, status_code = task_controller.list_tasks()
    return jsonify(tasks), status_code

# controllers/task_controller.py
def list_tasks():
    tasks = Task.query.options(joinedload(Task.user), joinedload(Task.category)).all()
    return [t.to_dict(include_relations=True) for t in tasks], 200
```

---

## Pattern 7: Deprecated APIs → Modern Runtime & ORM Equivalents

**Before (Deprecated Python 3.12 `datetime.utcnow()` and SQLAlchemy 2.0 `Query.get()`):**
```python
from datetime import datetime

user = User.query.get(user_id)
if task.due_date < datetime.utcnow():
    ...
```

**After (Timezone-aware UTC helper and `db.session.get()`):**
```python
from datetime import datetime, timezone
from database import db

def utc_now_naive() -> datetime:
    """Returns current UTC time using non-deprecated timezone-aware API, normalized for SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

user = db.session.get(User, user_id)
if task.due_date < utc_now_naive():
    ...
```

---

## Pattern 8: Missing Referential Integrity (Orphan Records) → Transactional Cascade Cleanup

**Before (Leaves orphan enrollments/payments or dangling category_id):**
```javascript
app.delete('/api/users/:id', (req, res) => {
    this.db.run("DELETE FROM users WHERE id = ?", [req.params.id], (err) => {
        res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.");
    });
});
```

**After (Transactional cleanup of dependent records):**
```javascript
// src/models/userModel.js
async function deleteUserWithDependencies(userId) {
    await db.runAsync('BEGIN TRANSACTION');
    try {
        await db.runAsync(
            'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)',
            [userId]
        );
        await db.runAsync('DELETE FROM enrollments WHERE user_id = ?', [userId]);
        const result = await db.runAsync('DELETE FROM users WHERE id = ?', [userId]);
        await db.runAsync('COMMIT');
        return result.changes > 0;
    } catch (err) {
        await db.runAsync('ROLLBACK');
        throw err;
    }
}
```

---

## Pattern 9: Repetitive Try/Except & Bare Excepts → Centralized Error Handling Middleware

**Before (Bare `except:` or repeated `try/except` in every route):**
```python
try:
    ...
except:
    return jsonify({'error': 'Erro interno'}), 500
```

**After (Centralized Error Middleware in `middlewares/error_handler.py`):**
```python
# middlewares/error_handler.py
from flask import jsonify
from werkzeug.exceptions import HTTPException

def register_error_handlers(app):
    @app.errorhandler(ValueError)
    def handle_value_error(err):
        return jsonify({"erro": str(err), "error": str(err), "sucesso": False}), 400

    @app.errorhandler(HTTPException)
    def handle_http_exception(err):
        return jsonify({"erro": err.description, "error": err.description, "sucesso": False}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(err):
        app.logger.exception("Unhandled exception: %s", err)
        return jsonify({"erro": "Erro interno do servidor", "error": "Erro interno", "sucesso": False}), 500
```

---

## Pattern 10: Multiple Count Queries & Magic Numbers → SQL Aggregation & Named Constants

**Before (9 separate `COUNT(*)` queries + magic numbers):**
```python
total = Task.query.count()
pending = Task.query.filter_by(status='pending').count()
in_progress = Task.query.filter_by(status='in_progress').count()
done = Task.query.filter_by(status='done').count()
cancelled = Task.query.filter_by(status='cancelled').count()
```

**After (Single SQL `GROUP BY` / `CASE` aggregation + named constants):**
```python
from sqlalchemy import func, case

row = db.session.query(
    func.count(Task.id).label('total'),
    func.sum(case((Task.status == 'pending', 1), else_=0)).label('pending'),
    func.sum(case((Task.status == 'in_progress', 1), else_=0)).label('in_progress'),
    func.sum(case((Task.status == 'done', 1), else_=0)).label('done'),
    func.sum(case((Task.status == 'cancelled', 1), else_=0)).label('cancelled'),
    func.sum(case(
        (db.and_(Task.due_date < utc_now_naive(), Task.status.notin_(['done', 'cancelled'])), 1),
        else_=0
    )).label('overdue')
).one()
```

---

## Pattern 11: Unauthenticated Arbitrary SQL & Destructive Admin Endpoints → Removal or Fail-Closed Protection

> **Rule:** Never fix only one endpoint when a Phase 2 finding cites multiple unsafe routes (e.g., removing `/admin/query` while moving `/admin/reset-db` unprotected into `views/routes.py`). Every flagged endpoint MUST be resolved.

**Before (Unauthenticated raw SQL and database wipe routes in `app.py`):**
```python
# app.py
@app.route("/admin/reset-db", methods=["POST"])
def reset_database():
    db = get_db()
    cursor = db.cursor()
    cursor.execute("DELETE FROM itens_pedido")
    cursor.execute("DELETE FROM pedidos")
    cursor.execute("DELETE FROM produtos")
    cursor.execute("DELETE FROM usuarios")
    db.commit()
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200

@app.route("/admin/query", methods=["POST"])
def executar_query():
    query = request.get_json().get("sql", "")
    get_db().cursor().execute(query)
    ...
```

**After — Option A (Preferred when not part of the public API contract): Complete Removal**
```python
# views/routes.py
# Both /admin/query and /admin/reset-db are completely removed from routes,
# controllers, and models so HTTP clients receive 404 Not Found.
api_bp.add_url_rule("/", "index", system_controller.index, methods=["GET"])
api_bp.add_url_rule("/health", "health_check", system_controller.health_check, methods=["GET"])
```

**After — Option B (When a destructive admin action is operationally required): Fail-Closed Admin Middleware**
```python
# middlewares/auth.py
import hmac
from functools import wraps
from flask import request, jsonify
from config.settings import Config

def require_admin_token(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        expected = Config.ADMIN_API_TOKEN  # Loaded from os.environ.get("ADMIN_API_TOKEN", "")
        provided = request.headers.get("X-Admin-Token", "")
        # Fail closed: deny if token is not configured or does not match
        if not expected or not hmac.compare_digest(provided, expected):
            return jsonify({"erro": "Acesso administrativo não autorizado", "sucesso": False}), 403
        return fn(*args, **kwargs)
    return wrapper
```

