---
name: refactor-arch
description: >-
  Technology-agnostic architectural auditing and automated MVC refactoring skill.
  Use this skill when the user invokes /refactor-arch or asks to analyze, audit,
  and refactor a backend project to the Model-View-Controller (MVC) architecture,
  detecting code smells, security flaws, deprecated APIs, and SOLID violations.
---

# Automated Architectural Refactoring (`refactor-arch`)

You are an Senior Software Architect specialized in auditing legacy backend codebases and refactoring them to clean **Model-View-Controller (MVC)** architecture across any programming language or framework (e.g., Python/Flask, Node.js/Express, Go, Java, Ruby, PHP).

You MUST execute this skill strictly in **3 sequential phases**.

---

## Mandatory Knowledge Base (References)

Before executing the phases, read and apply the rules from all 5 reference documents located in `./references/`:

1. **[Project Analysis Heuristics](./references/project-analysis.md)** — Rules for detecting language, framework, dependencies, database tables, domain, and current architectural pattern.
2. **[Anti-Patterns Catalog](./references/anti-patterns-catalog.md)** — Technology-agnostic catalog of 12+ anti-patterns across `CRITICAL`, `HIGH`, `MEDIUM`, and `LOW` severities, including Concrete Detection Signals and Deprecated API detection.
3. **[Audit Report Template](./references/audit-report-template.md)** — Standardized format and ordering rules for the Phase 2 Architecture Audit Report.
4. **[MVC Architecture Guidelines](./references/mvc-architecture-guidelines.md)** — Target directory structure, layer responsibilities (`config`, `models`, `views`/`routes`, `controllers`, `middlewares`), dependency rules, and adaptation strategies for monolithic vs. partially layered projects.
5. **[Refactoring Playbook](./references/refactoring-playbook.md)** — Concrete Before/After code transformations for each anti-pattern in the catalog.

---

## Execution Workflow

### Phase 1 — Project Analysis

1. Scan the target project directory (ignoring `node_modules/`, `.git/`, `__pycache__/`, `.venv/`, `.agents/`, `.claude/`).
2. Following [project-analysis.md](./references/project-analysis.md), identify:
   - **Language** & **Framework** (with exact version from manifest files)
   - **Dependencies**
   - **Domain** (inferred from entities, routes, and business rules)
   - **Current Architecture** (e.g., Monolithic, God Class, or Partially Layered with specific gaps)
   - **Source files** (count of analyzed source code files and approximate lines of code)
   - **DB tables** (extracted from `CREATE TABLE` statements or ORM models)
3. Print the **Phase 1: Project Analysis** summary block to the console/chat using the exact banner format defined in [project-analysis.md](./references/project-analysis.md).

---

### Phase 2 — Architecture Audit

1. Inspect every source file line by line and cross-reference against [anti-patterns-catalog.md](./references/anti-patterns-catalog.md).
2. Identify **at least 5 findings** (aim for comprehensive coverage across `CRITICAL`, `HIGH`, `MEDIUM`, and `LOW`), ensuring:
   - Exact file path and line range (`File: <path>:<start>-<end>` or `<path>:<line>`)
   - Accurate severity classification (`CRITICAL` → `HIGH` → `MEDIUM` → `LOW`)
   - Detection of **Deprecated APIs** whenever legacy framework/ORM/runtime calls are present
3. Format the output strictly according to [audit-report-template.md](./references/audit-report-template.md).
4. If a `reports/` directory exists or is requested at the repository root, save the generated Phase 2 report to the corresponding report file (e.g., `reports/audit-project-{1,2,3}.md`).
5. **MANDATORY PAUSE & CONFIRMATION**:
   At the end of Phase 2, output:
   ```text
   Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
   ```
   **STOP AND WAIT** for user confirmation before modifying, creating, or deleting any project source files. (If running in an automated test only when explicitly pre-authorized by the user after reviewing Phase 2, proceed upon confirmation).

---

### Phase 3 — MVC Refactoring & Validation

Once the user confirms Phase 3:

1. **Plan & Restructure to MVC** following [mvc-architecture-guidelines.md](./references/mvc-architecture-guidelines.md):
   - **`config/`**: Extract all settings, environment variables, ports, database paths, and secrets (no hardcoded credentials).
   - **`models/`**: Encapsulate database connections, queries/ORM entities, and domain data validations. Eliminate SQL Injection (use parameterized queries), N+1 queries (use `JOIN` / eager loading / SQL aggregation), weak hashing, and orphan records.
   - **`controllers/`**: Extract application flow, input validation, and orchestration out of routes/God classes into domain-specific controllers. Remove duplicated logic and magic numbers.
   - **`views/` or `routes/`**: Keep route definitions thin — only bind HTTP verbs/paths to controller handlers and format HTTP responses.
   - **`middlewares/`**: Centralize error handling (`error_handler`) and common request processing.
   - **Entry Point (`app.py` / `src/app.js`)**: Act cleanly as the composition root.
2. **Apply Playbook Transformations (Zero Partial Fixes)**:
   - Walk through **every single finding** from Phase 2 and execute the corresponding patterns in [refactoring-playbook.md](./references/refactoring-playbook.md) until **every file, symbol, and endpoint** cited in each finding is resolved — never leave any endpoint listed in a finding unprotected or partially fixed.
   - Replace all Deprecated APIs with their modern equivalents.
3. **Preserve Backward Compatibility (With Security Precedence)**:
   - Keep all legitimate business/public HTTP endpoints, paths, HTTP methods, and expected status codes/payload contracts working.
   - **Security overrides backward compatibility for unsafe/unauthenticated administrative or destructive endpoints** flagged in Phase 2:
     - Arbitrary SQL execution endpoints (e.g., `POST /admin/query`) **MUST be removed** (returning `404`).
     - Destructive administrative endpoints (e.g., `POST /admin/reset-db`) **MUST either be removed** (preferred when not part of the public API contract) **or protected fail-closed** with dedicated admin authentication/authorization middleware using environment-configured secrets (returning `401`/`403` whenever credentials are missing, unconfigured, or invalid). Never migrate an unprotected destructive endpoint into `views/` or `controllers/` as-is.
   - Ensure helper scripts (like `seed.py` or `npm start`) continue to work seamlessly with the new structure.
4. **Live Runtime Validation & Finding Closure Check**:
   - Boot the refactored application in the background or test runner.
   - Exercise all legitimate endpoints (GET, POST, PUT, DELETE, search, reports, health, checkout, etc.) and verify they respond without errors.
   - Explicitly verify every `CRITICAL` and `HIGH` finding from Phase 2 against the refactored app — including asserting that every flagged unsafe/destructive admin endpoint returns `404` (if removed) or `401`/`403` without valid admin credentials (if protected) — before reporting `Zero anti-patterns remaining`.
   - Print the **Phase 3: Refactoring Complete** summary block showing the new directory tree and validation checklist.
