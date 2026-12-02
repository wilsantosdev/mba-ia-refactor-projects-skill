# Anti-Patterns & Code Smells Catalog (Phase 2)

This catalog defines the technology-agnostic anti-patterns, security vulnerabilities, architectural violations, and deprecated API usages that **Phase 2** scans for.

---

## Severity Classification Scale

- **CRITICAL**: Severe security vulnerabilities (SQL Injection, RCE/Arbitrary SQL endpoint, Hardcoded/Exposed Secrets, Plaintext or Broken Cryptography) or complete architectural breakdown (God Class/Module mixing DB, routing, and multi-domain logic).
- **HIGH**: Strong violations of MVC or SOLID principles that impede maintainability, testing, or data integrity (Fat Routes/Controllers with heavy business logic, Callback Hell, Global Mutable State, Missing Referential Integrity / Orphan Records, Sensitive Data Exposure in DTOs).
- **MEDIUM**: Performance bottlenecks, lack of standardization, or missing cross-cutting concerns (N+1 Query Problem, Duplicated Validation/Serialization Logic, Centralized Error Handling Absence / Bare Except, Unused/Dead Services & Modules).
- **LOW**: Code hygiene, readability, and modernization issues (Deprecated APIs, Magic Numbers & Hardcoded Domain Lists, Poor Variable Naming / Unused Imports / Debug Prints).

---

## Catalog of Anti-Patterns (12 Patterns)

### 1. [CRITICAL] SQL Injection, Arbitrary Query Execution & Unprotected Destructive Admin Endpoints
- **Category**: Security / Data Access
- **Detection Signals**:
  - SQL queries built via string concatenation (`"SELECT * FROM ... WHERE id = " + str(id)`, `f"SELECT ... {var}"`, `` `SELECT ... ${var}` ``) instead of parameterized placeholders (`?`, `%s`, `:param`).
  - Administrative endpoints that accept raw SQL strings from request payloads (e.g., `POST /admin/query` executing `cursor.execute(req.body.sql)`) or destructive unauthenticated endpoints that wipe/alter tables (e.g., `POST /admin/reset-db`).
- **Impact**: Attackers can read, modify, or destroy the entire database or bypass authentication (`' OR '1'='1`).
- **Recommendation**: Use parameterized queries (`cursor.execute("... WHERE id = ?", (id,))`) or ORM bindings; **remove** arbitrary SQL execution endpoints (`POST /admin/query`), and **remove** (preferred) or **protect fail-closed** with dedicated admin authentication middleware any destructive administrative endpoint (`POST /admin/reset-db`). Every endpoint cited in the finding MUST be resolved in Phase 3.

### 2. [CRITICAL] Hardcoded Credentials & Secret Exposure
- **Category**: Security / Configuration
- **Detection Signals**:
  - Secret keys, database passwords, payment gateway keys, or SMTP credentials hardcoded in source code (`app.config["SECRET_KEY"] = "..."`, `dbPass: "senha_super_secreta..."`, `paymentGatewayKey: "pk_live_..."`, `self.email_password = "senha123"`).
  - Endpoints (like `/health`) or logs (`console.log`) printing or returning secret keys and payment tokens in plaintext.
- **Impact**: Credential leakage in version control and runtime responses compromises production environments.
- **Recommendation**: Extract all configuration and secrets to a dedicated `config/` module reading from `os.environ` / `process.env` with safe development defaults, and never expose secrets in logs or HTTP responses.

### 3. [CRITICAL] God Class / Monolithic Multi-Domain Module
- **Category**: Architecture / Single Responsibility Principle (SRP)
- **Detection Signals**:
  - A single class (e.g., `AppManager`) or single file (`models.py`, `controllers.py`) exceeding 100–300+ lines that mixes multiple distinct domains (Users, Products, Orders, Courses, Payments, Reports) and/or combines DB schema initialization, HTTP route binding, business rules, and persistence.
- **Impact**: High cognitive load, tight coupling, merge conflicts, and inability to unit test components in isolation.
- **Recommendation**: Split by architectural layer (`models/`, `controllers/`, `routes/` or `views/`) and by domain entity (e.g., `produto_model.py`, `pedido_controller.py`, `checkoutController.js`).

### 4. [CRITICAL] Plaintext Passwords, Weak Hashing & Sensitive Field Leakage
- **Category**: Security / Authentication & Serialization
- **Detection Signals**:
  - Storing passwords in plaintext in the database (`INSERT INTO usuarios ... senha`), using broken/custom hashing (`hashlib.md5(...)`, custom base64 loops like `badCrypto()`), or returning password fields (`senha`, `password`, `pass`) in model serialization (`to_dict()`, `SELECT * FROM usuarios`).
  - Logging raw credit card numbers (`console.log(\`Processando cartão \${cc}\`)`) or generating predictable fake tokens (`'fake-jwt-token-' + str(user.id)`).
- **Impact**: Compromised user accounts and violation of data privacy standards (LGPD/GDPR/PCI-DSS).
- **Recommendation**: Hash passwords with a secure algorithm (`werkzeug.security.generate_password_hash` / `scrypt` / `pbkdf2_hmac`), mask sensitive data in logs, and strip `password`/`senha` from all response DTOs.

### 5. [HIGH] Fat Routes / Business Logic in Routing or Data Layer (MVC Violation)
- **Category**: Architecture / Separation of Concerns
- **Detection Signals**:
  - Route handlers (`@bp.route(...)`, `app.post(...)`) directly executing ORM/SQL queries (`Task.query.filter...`, `this.db.get(...)`), computing financial discounts, calculating statistics, validating fields inline, or simulating notifications.
  - Alternatively, data access files (`models.py`) computing business rules like tiered revenue discounts (`if faturamento > 10000: desconto = ...`).
- **Impact**: Violates MVC boundaries; business rules cannot be reused across endpoints or tested without an HTTP context.
- **Recommendation**: Keep routes (`routes/` or `views/`) strictly for HTTP routing, move orchestration and business rules to `controllers/`, and keep data persistence/domain rules in `models/`.

### 6. [HIGH] Callback Hell / Deeply Nested Asynchronous Control Flow
- **Category**: Maintainability / Control Flow
- **Detection Signals**:
  - 3 or more levels of nested callbacks (e.g., `this.db.get(..., () => { this.db.get(..., () => { this.db.run(..., () => { ... }) }) })`) or manual async counter variables (`coursesPending--`, `enrPending--`) to synchronize parallel callbacks.
- **Impact**: Prone to race conditions, unhandled error paths, and unreadable "Pyramid of Doom" code.
- **Recommendation**: Wrap database operations in Promises and use `async/await` inside Models and Controllers, or use a single SQL `JOIN` / aggregation query.

### 7. [HIGH] Tight Coupling, Global Mutable State & Lack of Dependency Injection
- **Category**: Architecture / SOLID (Dependency Inversion)
- **Detection Signals**:
  - Module-level mutable state (`global db_connection`, `let globalCache = {}`, `let totalRevenue = 0`) mutated directly across requests.
  - Direct instantiation of concrete database connections inside constructors (`this.db = new sqlite3.Database(':memory:')`) without allowing injection or centralized connection management.
- **Impact**: Thread-safety bugs, memory leaks, state pollution between tests, and inability to mock dependencies.
- **Recommendation**: Manage database connections via application context (`flask.g`) or an injected database module (`config/database.js`), and encapsulate state in well-defined services/models.

### 8. [HIGH] Missing Referential Integrity & Orphan Records on Delete
- **Category**: Data Integrity / Persistence
- **Detection Signals**:
  - Deleting a parent record (`DELETE FROM users WHERE id = ?` or `db.session.delete(cat)`) without cascading, unlinking, or cleaning up dependent child records (`enrollments`, `payments`, `tasks`, `itens_pedido`), or deleting multi-step order records without atomic transactions.
- **Impact**: Leaves corrupted/orphan records in the database and causes inaccurate financial or productivity reports.
- **Recommendation**: Execute cascading cleanup or foreign-key updates inside an atomic transaction before deleting the parent entity.

### 9. [MEDIUM] N+1 Query Problem & In-Memory Aggregation
- **Category**: Performance / Database
- **Detection Signals**:
  - Executing database queries inside a `for` or `forEach` loop (`for row in rows: cursor.execute(...)`, `for t in tasks: User.query.get(t.user_id)`, `courses.forEach(c => db.all("SELECT * FROM enrollments..."))`).
  - Issuing multiple separate `COUNT(*)` queries for each status/priority or fetching all rows (`Task.query.all()`) just to count overdue items in Python/JS loops.
- **Impact**: Query count grows linearly or quadratically ($O(N)$ or $O(N \times M)$) with dataset size, causing severe latency.
- **Recommendation**: Use SQL `JOIN`s, `GROUP BY` / `CASE WHEN` aggregations, batch `IN (?)` queries, or ORM eager loading (`joinedload`).

### 10. [MEDIUM] Code Duplication (DRY Violation) & Dead Code
- **Category**: Maintainability / Standardization
- **Detection Signals**:
  - Identical dictionary serialization, overdue calculation (`if t.due_date and t.due_date < datetime.utcnow()...`), or input validation blocks copy-pasted across multiple routes (`create_task` vs `update_task`, `get_pedidos_usuario` vs `get_todos_pedidos`), while existing model methods (`Task.to_dict()`, `Task.is_overdue()`, `utils/helpers.py:process_task_data`) or services (`NotificationService`) sit completely unused.
- **Impact**: Bug fixes must be repeated in multiple places, leading to inconsistent behavior across endpoints.
- **Recommendation**: Delegate to centralized Model methods (`to_dict()`, `is_overdue()`), shared validators, and integrate or remove dead utility code.

### 11. [MEDIUM] Missing Centralized Error Handling & Bare Excepts
- **Category**: Reliability / Observability
- **Detection Signals**:
  - Repetitive `try ... except Exception as e: return jsonify({"erro": str(e)}), 500` in every single function, or bare `except:` blocks that swallow stack traces and even system signals.
  - Leaking raw internal database exceptions (`str(e)`) to API clients.
- **Impact**: Obscures debugging, duplicates boilerplate across controllers, and leaks internal implementation details.
- **Recommendation**: Implement a centralized error-handling middleware (`middlewares/error_handler.py` or `middlewares/errorHandler.js`) and catch specific exceptions.

### 12. [LOW] Deprecated APIs, Magic Numbers & Code Hygiene
- **Category**: Modernization & Readability
- **Detection Signals (Deprecated APIs)**:
  - **Python (`datetime`)**: `datetime.utcnow()` is deprecated in Python 3.12+ → Replace with timezone-aware `datetime.now(timezone.utc)` (or normalized naive UTC helper from `datetime.now(timezone.utc).replace(tzinfo=None)` for SQLite compatibility).
  - **SQLAlchemy 2.0 / Flask-SQLAlchemy 3.x**: Legacy `Model.query.get(id)` is deprecated → Replace with `db.session.get(Model, id)`.
  - **Express / Node.js**: Legacy `res.send("string")` with non-JSON error text in a JSON REST API, or `function(err)` callbacks without standard error forwarding (`next(err)`).
- **Detection Signals (Magic Numbers & Hygiene)**:
  - Unexplained numeric literals in business rules (`10000`, `0.1`, `5000`, `0.05`, `1000`, `0.02`, `200`, `1`, `5`, `"4"` for card prefix).
  - Cryptic single-letter variables (`u`, `e`, `p`, `cid`, `cc`, `c`, `t`), unused imports (`import os, sys, json, math`), `type(x) == list` instead of `isinstance(x, list)`, and scattered `print()` / `console.log()` debug statements.
- **Impact**: Triggers runtime deprecation warnings, breaks on future runtime upgrades, and reduces code readability.
- **Recommendation**: Upgrade deprecated calls to their modern equivalents, extract magic numbers into named constants, use descriptive variable names, and clean up unused imports.
