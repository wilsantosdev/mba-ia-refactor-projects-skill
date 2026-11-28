# Target MVC Architecture Guidelines (Phase 3)

This reference defines the target **Model-View-Controller (MVC)** architecture, layer boundaries, directory conventions, and adaptation rules for **Phase 3**.

---

## 1. Layer Responsibilities & Dependency Flow

In a backend REST API, the MVC pattern maps as follows:

```text
HTTP Request → Views / Routes → Controllers → Models → Database
                     ↓
         Middlewares (Error Handling / Auth)
```

### Strict Layer Rules

| Layer | Directory | Allowed Responsibilities | Forbidden in this Layer |
|---|---|---|---|
| **Config** | `config/` | Environment variables (`os.environ` / `process.env`), app constants, database connection factory/initialization | Business logic, HTTP routing, domain queries |
| **Models** | `models/` | Data schema/ORM entities, parameterized SQL queries, data serialization (`to_dict`), atomic transactions, domain invariants | Reading `request` objects, returning HTTP status codes (`jsonify`, `res.status`), hardcoded secrets |
| **Views / Routes** | `views/` or `routes/` | Declaring URL endpoints/Blueprints/Routers, binding HTTP methods to Controller actions, JSON response presentation | Direct database/ORM calls (`get_db()`, `Model.query`), complex `if/else` business rules, SQL queries |
| **Controllers** | `controllers/` | Coordinating request flow, parsing/validating inputs, invoking one or more Models/Services, returning structured results/HTTP responses | Raw SQL strings, `CREATE TABLE` DDL, global mutable state |
| **Middlewares** | `middlewares/` | Centralized error handling (`error_handler`), request logging, standardized error JSON formatting | Domain business logic |
| **Composition Root** | `app.py` / `src/app.js` | Initializing framework instance, loading config, registering blueprints/routes and error middlewares, starting server | Inline domain routes (like `/admin/query`), direct SQL statements |

---

## 2. Target Directory Structures by Stack & Project Archetype

### A. Python / Flask — From Flat Monolith (e.g., `code-smells-project`)

Organize into clean MVC packages while keeping `app.py` at the project root so `python app.py` runs seamlessly:

```text
code-smells-project/
├── config/
│   ├── __init__.py
│   ├── settings.py            # Environment config (SECRET_KEY, DEBUG, DB_PATH, constants)
│   └── database.py            # SQLite connection management & schema/seed initialization
├── models/
│   ├── __init__.py
│   ├── produto_model.py       # Parameterized queries for products
│   ├── usuario_model.py       # Parameterized queries + password hashing for users
│   └── pedido_model.py        # Transactional order creation + JOIN-based queries (no N+1)
├── controllers/
│   ├── __init__.py
│   ├── produto_controller.py  # Product validation & orchestration
│   ├── usuario_controller.py  # User registration, login & lookup orchestration
│   ├── pedido_controller.py   # Order creation, status updates & sales report logic
│   └── system_controller.py   # Health check & index metadata (no secret leakage)
├── views/
│   ├── __init__.py
│   └── routes.py              # Flask Blueprints / URL rules binding endpoints to controllers
├── middlewares/
│   ├── __init__.py
│   └── error_handler.py       # Centralized Flask error handlers (400, 404, 500, ValueError)
├── app.py                     # Composition root (create_app / app runner)
└── requirements.txt
```

### B. Node.js / Express — From God Class Monolith (e.g., `ecommerce-api-legacy`)

Keep `src/app.js` as the entry point (matching `package.json` `"main": "src/app.js"`):

```text
ecommerce-api-legacy/
├── src/
│   ├── config/
│   │   ├── env.js             # Environment config (PORT, keys from process.env, constants)
│   │   └── database.js        # Promise-wrapped SQLite connection & schema/seed init
│   ├── models/
│   │   ├── userModel.js       # User queries, secure scrypt/crypto password hashing, cascade delete
│   │   ├── courseModel.js     # Course queries
│   │   ├── enrollmentModel.js # Enrollment & payment transactional persistence + audit log
│   │   └── reportModel.js     # Single JOIN/GROUP BY financial report query (eliminating N+1)
│   ├── controllers/
│   │   ├── checkoutController.js # Checkout validation, payment gateway simulation & enrollment flow
│   │   ├── reportController.js   # Financial report controller
│   │   └── userController.js     # User deletion controller with referential cleanup
│   ├── views/                 # (or routes/)
│   │   └── routes.js          # Express Router mapping /api/checkout, /api/admin/financial-report, /api/users/:id
│   ├── middlewares/
│   │   └── errorHandler.js    # Express global error handling middleware
│   └── app.js                 # Composition root
├── api.http
└── package.json
```

### C. Python / Flask — From Partially Organized Project (e.g., `task-manager-api`)

Adapt to the existing structure (`models/`, `routes/`, `services/`, `utils/`) by introducing the missing MVC layers (`config/`, `controllers/`, `middlewares/`) and thinning out `routes/`:

```text
task-manager-api/
├── config/
│   ├── __init__.py
│   └── settings.py            # Environment config (SECRET_KEY, SQLALCHEMY_DATABASE_URI, constants)
├── models/
│   ├── __init__.py
│   ├── user.py                # Secure password hashing, to_dict() without password field
│   ├── task.py                # Modern datetime(timezone.utc), to_dict(include_relations=True)
│   └── category.py            # Category model
├── controllers/
│   ├── __init__.py
│   ├── task_controller.py     # Business logic extracted from task_routes, eager loading, SQL stats
│   ├── user_controller.py     # Business logic extracted from user_routes, secure login token
│   └── report_controller.py   # Aggregated SQL reports & category CRUD with referential integrity
├── routes/                    # (Acts as the MVC View/Routing layer)
│   ├── __init__.py
│   ├── task_routes.py         # Thin Flask Blueprint delegating to task_controller
│   ├── user_routes.py         # Thin Flask Blueprint delegating to user_controller
│   └── report_routes.py       # Thin Flask Blueprint delegating to report_controller
├── services/
│   ├── __init__.py
│   └── notification_service.py # Env-based SMTP credentials (no hardcoded passwords)
├── middlewares/
│   ├── __init__.py
│   └── error_handler.py       # Centralized HTTP & SQLAlchemy error handler
├── utils/
│   ├── __init__.py
│   └── helpers.py             # Clean, actively used validation & formatting helpers
├── database.py                # SQLAlchemy db instance
├── seed.py                    # Compatible seed script using modern APIs
├── app.py                     # Composition root
└── requirements.txt
```

---

## 3. Phase 3 Completion Output Format

After refactoring and running live validation against the booted server, output:

```text
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<ASCII directory tree of the refactored project>

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Zero anti-patterns remaining
================================
```
