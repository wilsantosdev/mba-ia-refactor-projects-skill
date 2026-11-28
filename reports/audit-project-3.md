================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:     Flask 3.0.0
Dependencies:  flask==3.0.0, flask-sqlalchemy==3.1.1, flask-cors==4.0.0, marshmallow==3.20.1, requests==2.31.0, python-dotenv==1.0.0
Domain:        Task Manager API (gerenciamento de tarefas, usuários, categorias e relatórios de produtividade)
Architecture:  Parcialmente organizada em camadas (models/, routes/, services/, utils/), porém sem camada de Controllers e Config, com lógica de negócio pesada presa nas rotas
Source files:  10 files analyzed (1,115 lines of code, excluding __init__.py and seed.py)
DB tables:     users, tasks, categories
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 + Flask-SQLAlchemy 3.1.1
Files:   10 analyzed | ~1,115 lines of code

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 3 | LOW: 3

## Findings

### [CRITICAL] Hardcoded Secret Key & Hardcoded SMTP Password
File: app.py:11-13, services/notification_service.py:7-10
Description: `app.py` define `app.config['SECRET_KEY'] = 'super-secret-key-123'` e `SQLALCHEMY_DATABASE_URI = 'sqlite:///tasks.db'` hardcoded no código, apesar de `python-dotenv` estar listado no `requirements.txt`. Além disso, `services/notification_service.py` contém credenciais de e-mail hardcoded no construtor: `self.email_user = 'taskmanager@gmail.com'` e `self.email_password = 'senha123'`.
Impact: Exposição de segredos de aplicação e credenciais de servidor SMTP no controle de versão.
Recommendation: Criar `config/settings.py` carregando `SECRET_KEY`, `SQLALCHEMY_DATABASE_URI` e credenciais de SMTP a partir de variáveis de ambiente (`os.environ.get(...)`).

### [CRITICAL] Weak MD5 Password Hashing Without Salt
File: models/user.py:27-32
Description: O modelo `User` utiliza `hashlib.md5(pwd.encode()).hexdigest()` sem salt em `set_password` e `check_password`. O algoritmo MD5 é criptograficamente quebrado e vulnerável a ataques de Rainbow Tables e força bruta em alta velocidade.
Impact: Comprometimento imediato de todas as senhas de usuários caso o banco de dados seja acessado.
Recommendation: Substituir `hashlib.md5` por `werkzeug.security.generate_password_hash` e `check_password_hash` (PBKDF2/Scrypt com salt).

### [CRITICAL] Password Hash Exposure in `User.to_dict()` & API Responses
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: O método `User.to_dict()` inclui explicitamente `'password': self.password` no dicionário retornado (linha 21). Como consequência, os endpoints `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login` vazam o hash da senha do usuário no JSON de resposta. Além disso, `POST /login` (`routes/user_routes.py:210`) retorna um token previsível `'fake-jwt-token-' + str(user.id)`.
Impact: Qualquer consumidor da API que consulte um perfil de usuário recebe o hash da senha (que, combinado ao uso de MD5, permite descobrir a senha original instantaneamente) e pode forjar tokens de autenticação apenas trocando o ID numérico.
Recommendation: Remover o campo `'password'` de `User.to_dict()` e gerar um token assinado/criptograficamente seguro (`secrets.token_urlsafe` ou HMAC com `SECRET_KEY`).

### [HIGH] Missing Controller Layer — Business Logic & Direct ORM Queries in Routes
File: routes/task_routes.py:11-299, routes/user_routes.py:10-211, routes/report_routes.py:12-223
Description: Embora o projeto possua as pastas `models/` e `routes/`, não existe a camada `controllers/` do padrão MVC. Os arquivos em `routes/` acumulam roteamento HTTP, parsing de `request`, validações de domínio, queries diretas do SQLAlchemy (`Task.query`, `User.query`, `Category.query`, `db.session.add/commit/rollback`), cálculos estatísticos e serialização manual. Além disso, `routes/report_routes.py` mistura relatórios (`/reports/*`) com o CRUD completo de `/categories` (linhas 157-223).
Impact: Forte violação do padrão MVC e do Princípio da Responsabilidade Única (SRP). As rotas têm entre 200 e 300 linhas cada e não podem ter sua lógica reutilizada ou testada fora do contexto HTTP.
Recommendation: Criar a camada `controllers/` (`task_controller.py`, `user_controller.py`, `report_controller.py`), deixando `routes/*.py` apenas como camada fina de roteamento/apresentação HTTP.

### [HIGH] Dead Modules & Ignored Domain Methods (Architectural Disconnect)
File: services/notification_service.py:1-48, utils/helpers.py:19-116, models/task.py:23-60, models/user.py:34-38
Description: O projeto possui código criado especificamente para organizar responsabilidades que foi completamente ignorado pelas rotas:
1. `NotificationService` (`services/notification_service.py`) nunca é importado em nenhum lugar do projeto.
2. `utils/helpers.py` define `validate_email`, `sanitize_string`, `parse_date`, `is_valid_color`, `process_task_data` e constantes `VALID_STATUSES`, `VALID_ROLES`, etc. (linhas 19-116), mas nenhum deles é usado; `report_routes.py:7` importa `format_date` e `calculate_percentage` e também não os utiliza.
3. `Task.to_dict()`, `Task.validate_status()`, `Task.validate_priority()` e `Task.is_overdue()` (`models/task.py:23-60`) são ignorados em `get_tasks`, `get_user_tasks`, `task_stats` e `summary_report`, que reimplementam tudo manualmente.
Impact: Falsa sensação de arquitetura em camadas; correções feitas nos Models ou em `utils/helpers.py` não surtem efeito nas rotas.
Recommendation: Integrar os métodos de domínio dos Models (`to_dict`, `is_overdue`, validações) e os helpers de `utils/helpers.py` dentro dos novos `controllers/`.

### [HIGH] Severe N+1 Query Problem in Task Listing, User Productivity & Categories
File: routes/task_routes.py:14-59, routes/user_routes.py:12-24, routes/report_routes.py:53-68, routes/report_routes.py:159-165
Description: Múltiplos endpoints executam queries dentro de loops:
1. `GET /tasks` (`task_routes.py:41-55`): Para cada task retornada, executa `User.query.get(t.user_id)` e `Category.query.get(t.category_id)` dentro do loop `for t in tasks` ($1 + 2N$ queries).
2. `GET /users` (`user_routes.py:22`): Acessa `len(u.tasks)` via lazy-loading para cada usuário ($1 + N$ queries).
3. `GET /reports/summary` (`report_routes.py:55-68`): Para cada usuário, executa `Task.query.filter_by(user_id=u.id).all()` dentro do loop.
4. `GET /categories` (`report_routes.py:161-164`): Para cada categoria, executa `Task.query.filter_by(category_id=c.id).count()`.
Impact: Degradação severa de performance à medida que o número de tasks, usuários e categorias cresce.
Recommendation: Utilizar `joinedload(Task.user, Task.category)` na listagem de tasks e agregações SQL (`func.count`, `GROUP BY`, `outerjoin`) nos relatórios e contagens.

### [HIGH] Missing Referential Integrity Cleanup on Category Deletion & Unsafe Update Payload
File: routes/report_routes.py:190-223
Description: `DELETE /categories/<int:cat_id>` (linhas 211-223) deleta a categoria sem desvincular (`category_id = None`) as tasks associadas a ela. Além disso, `PUT /categories/<int:cat_id>` (linha 197) faz `'name' in data` sem verificar se `data` é `None`, lançando `TypeError` não tratado caso o body JSON esteja vazio.
Impact: Tasks ficam com chave estrangeira apontando para categoria inexistente e requisições `PUT` sem body causam erro 500.
Recommendation: Validar o payload em `update_category` e desvincular (`Task.query.filter_by(category_id=cat_id).update({'category_id': None})`) antes de remover a categoria na mesma transação.

### [MEDIUM] Excessive Database Round-Trips & In-Memory Table Scans for Statistics
File: routes/task_routes.py:274-298, routes/report_routes.py:15-52
Description: `GET /tasks/stats` executa 5 queries `COUNT(*)` separadas e depois carrega todas as tasks na memória (`Task.query.all()`) para contar as atrasadas em Python. `GET /reports/summary` executa 14 queries `COUNT(*)` separadas (por status, por prioridade 1..5, últimos 7 dias) mais um `Task.query.all()`.
Impact: Desperdício de memória e dezenas de round-trips ao banco de dados para obter contadores simples.
Recommendation: Consolidar contagens com `sqlalchemy.func.count` / `case` e filtrar tasks atrasadas diretamente via query SQL (`Task.due_date < now`, `Task.status.notin_(['done', 'cancelled'])`).

### [MEDIUM] Massive Duplication of Serialization, Overdue Logic & Input Validation
File: routes/task_routes.py:17-40, routes/task_routes.py:71-80, routes/task_routes.py:92-214, routes/user_routes.py:161-181
Description: O bloco de 10 linhas com 3 `if`s aninhados para verificar se uma task está atrasada (`if t.due_date: if t.due_date < datetime.utcnow(): if t.status != 'done'...`) está copiado e colado em 6 lugares diferentes (`models/task.py:50`, `task_routes.py:30`, `task_routes.py:71`, `task_routes.py:284`, `user_routes.py:171`, `report_routes.py:34`, `report_routes.py:132`). A validação de criação e atualização de tasks (`task_routes.py:92-145` e `166-214`) também é duplicada.
Impact: Qualquer ajuste na regra de atraso ou validação de task exige editar 6 arquivos/funções diferentes.
Recommendation: Centralizar a propriedade `overdue` diretamente em `Task.to_dict()` usando `self.is_overdue()` e unificar a validação de payload no `task_controller.py`.

### [MEDIUM] Bare `except:` Clauses & Lack of Centralized Error Handling Middleware
File: routes/task_routes.py:62, routes/task_routes.py:137, routes/task_routes.py:204, routes/task_routes.py:236, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221
Description: Há 11 blocos `except:` genéricos (bare except) espalhados pelas rotas e `utils/helpers.py`, capturando até mesmo `SystemExit`/`KeyboardInterrupt` e ocultando erros reais sem logging estruturado ou handler global.
Impact: Dificulta o diagnóstico de falhas e espalha tratamento repetitivo de erro 500 por todas as rotas.
Recommendation: Substituir `except:` por exceções específicas (`ValueError`, `SQLAlchemyError`) e registrar um middleware global em `middlewares/error_handler.py`.

### [LOW] Deprecated APIs: `datetime.utcnow()` (Python 3.12+) & `Query.get()` (SQLAlchemy 2.0)
File: models/user.py:14, models/task.py:15-16, models/task.py:52, models/category.py:11, routes/task_routes.py:31-285, routes/user_routes.py:29-172, routes/report_routes.py:35-213
Description: O projeto faz uso intensivo de duas APIs formalmente depreciadas:
1. `datetime.utcnow()` (usado 19 vezes em `models/`, `routes/`, `services/`, `utils/` e `seed.py`), depreciado no Python 3.12+ em favor de objetos timezone-aware `datetime.now(timezone.utc)`.
2. `Model.query.get(id)` (usado 16 vezes em `task_routes.py`, `user_routes.py` e `report_routes.py`), depreciado no SQLAlchemy 2.0 / Flask-SQLAlchemy 3.1 (`LegacyAPIWarning: The Query.get() method is considered legacy`) em favor de `db.session.get(Model, id)`.
Impact: Gera múltiplos `DeprecationWarning` e `LegacyAPIWarning` em tempo de execução e quebrará em versões futuras do Python e SQLAlchemy.
Recommendation: Substituir todas as chamadas `Model.query.get(id)` por `db.session.get(Model, id)` e criar um helper `utc_now()` baseado em `datetime.now(timezone.utc).replace(tzinfo=None)`.

### [LOW] Unhandled Type Conversion in Search Query Parameters
File: routes/task_routes.py:260-264
Description: Em `GET /tasks/search`, os parâmetros `priority` e `user_id` da query string são convertidos diretamente com `int(priority)` e `int(user_id)` sem validação. Se o cliente passar `?priority=alta`, a rota lança `ValueError` não tratado (erro 500 em vez de 400).
Impact: Falha 500 em entradas inválidas de filtro de busca.
Recommendation: Validar a conversão numérica dos filtros e retornar HTTP 400 com mensagem clara caso não sejam inteiros válidos.

### [LOW] Unused Imports, Non-Pythonic Type Checks & Redundant Boolean Returns
File: app.py:7, models/task.py:3, models/task.py:38-60, models/user.py:34-38, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:8, utils/helpers.py:3-7
Description: Dezenas de imports não utilizados (`sys, json` em `app.py`; `json` em `models/task.py`; `json, os, sys, time` em `task_routes.py`; `hashlib, json` em `user_routes.py`; `json` em `report_routes.py`; `os, json, sys, math, hashlib` em `utils/helpers.py`), uso de `type(tags) == list` em vez de `isinstance(tags, list)`, e estruturas `if cond: return True else: return False` redundantes.
Impact: Poluição visual do código e violação das boas práticas PEP 8.
Recommendation: Limpar imports ociosos, usar `isinstance()` e simplificar expressões booleanas.

================================
Total: 13 findings
================================
