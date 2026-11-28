# Project Analysis Heuristics (Phase 1)

This reference defines the technology-agnostic heuristics used in **Phase 1** to inspect a codebase, detect its stack, map its current architecture, and output a standardized summary.

---

## 1. Stack & Dependency Detection

Inspect manifest and configuration files at the root of the target project:

| Indicator File | Language | Framework Detection | Version & Dependencies Source |
|---|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile` | Python | Look for `flask`, `django`, `fastapi`, `tornado` | Parse pinned versions (`==`, `>=`) in manifest |
| `package.json` | JavaScript / TypeScript (Node.js) | Look for `express`, `fastify`, `@nestjs/core`, `koa` | Parse `dependencies` and `devDependencies` in `package.json` |
| `go.mod` | Go | Look for `gin-gonic/gin`, `gofiber/fiber`, `go-chi/chi`, `net/http` | Parse `require (...)` block |
| `pom.xml`, `build.gradle` | Java / Kotlin | Look for `spring-boot-starter-web`, `quarkus`, `micronaut` | Parse Maven/Gradle dependencies |
| `Gemfile` | Ruby | Look for `rails`, `sinatra`, `hanami` | Parse `gem` declarations |
| `composer.json` | PHP | Look for `laravel/framework`, `symfony`, `slim/slim` | Parse `require` object |

---

## 2. Database & Schema Detection

Identify the persistence technology and map all tables/collections:

1. **Raw SQL / Query Builders**:
   - Search for `sqlite3`, `pg`, `mysql2`, `psycopg2`, `database.py`, or connection strings (`:memory:`, `.db`, `postgres://`).
   - Extract table names from `CREATE TABLE [IF NOT EXISTS] <table_name>` or `FROM <table_name>` / `INTO <table_name>`.
2. **ORM / Declarative Models**:
   - Search for `SQLAlchemy` (`db.Model`, `__tablename__`), `Prisma`, `Sequelize`, `TypeORM`, `Mongoose`, `ActiveRecord`.
   - Extract table names from `__tablename__ = '...'`, `@Entity('...')`, or class definitions inheriting from base ORM models.

---

## 3. Domain Inference

Determine the functional business domain of the project by combining:
- **Entities / Tables**: e.g., `produtos`, `pedidos`, `itens_pedido`, `usuarios` → *E-commerce API*; `courses`, `enrollments`, `payments`, `users` → *LMS (Learning Management System) API with Checkout*; `tasks`, `categories`, `users` → *Task Manager API*.
- **Endpoints / Routes**: Inspect URL prefixes (`/produtos`, `/pedidos`, `/api/checkout`, `/api/admin/financial-report`, `/tasks`, `/reports/summary`).

---

## 4. Current Architecture Mapping

Classify the existing codebase organization into one of the following categories:

1. **Monolithic / Flat (Unstructured)**:
   - All files sit in the root directory or a single folder (`app.py`, `controllers.py`, `models.py`, `database.py`).
   - Single files aggregate multiple domains (e.g., one `models.py` handling Products, Users, Orders, Reports).
2. **God Class / Frankenstein Monolith**:
   - A single manager class (e.g., `AppManager.js`) holds database initialization, table creation, seed data, HTTP routing, payment processing, and reporting callbacks.
3. **Partially Layered (Incomplete / Violated MVC)**:
   - Has folders like `models/`, `routes/`, `services/`, `utils/`, **but** lacks a dedicated `controllers/` or `config/` layer.
   - Route handlers (`routes/*.py`) contain heavy business logic, direct ORM queries (`Model.query`), N+1 loops, and inline validations instead of delegating to Controllers.
   - Dead/unused services or utility functions exist alongside duplicated route logic.

---

## 5. Required Phase 1 Output Format

Always output the Phase 1 analysis using this exact structure:

```text
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <Detected Language>
Framework:     <Framework Name + Version>
Dependencies:  <Comma-separated list of key dependencies>
Domain:        <Business domain description and core entities>
Architecture:  <Current architecture classification + brief structural explanation>
Source files:  <N> files analyzed (<total lines> lines of code)
DB tables:     <Comma-separated list of database tables>
================================
```
