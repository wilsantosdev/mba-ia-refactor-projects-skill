# Criação de Skills — Refatoração Arquitetural Automatizada (`refactor-arch`)

Este repositório apresenta a concepção, construção e validação da skill **`refactor-arch`**, desenvolvida para automatizar a análise de stack, auditoria arquitetural/segurança e refatoração completa de projetos legados para o padrão **MVC (Model-View-Controller)** de forma agnóstica de tecnologia.

A skill foi testada e validada em 3 projetos com arquiteturas e tecnologias distintas:
1. **`code-smells-project/`** — Python 3 + Flask 3.1.1 + SQLite (API de E-commerce monolítica em 4 arquivos)
2. **`ecommerce-api-legacy/`** — Node.js + Express 4.18.2 + SQLite (LMS API com fluxo de checkout centrada em uma *God Class*)
3. **`task-manager-api/`** — Python 3 + Flask 3.0.0 + Flask-SQLAlchemy 3.1.1 (API de Task Manager parcialmente dividida em pastas, mas sem camada de Controllers e com falhas graves de segurança e performance)

---

## Sumário

1. [A) Análise Manual](#a-análise-manual)
2. [B) Construção da Skill](#b-construção-da-skill)
3. [C) Resultados](#c-resultados)
4. [D) Como Executar](#d-como-executar)

---

## A) Análise Manual

Antes de projetar a skill `refactor-arch`, os três projetos foram inspecionados manualmente linha a linha para mapear as vulnerabilidades de segurança, violações de MVC/SOLID, gargalos de banco de dados e problemas de higiene de código.

### 1. Projeto 1 — `code-smells-project` (Python / Flask — E-commerce API)

| # | Severidade | Problema Identificado | Arquivo e Linhas | Justificativa e Impacto Arquitetural |
|---|---|---|---|---|
| 1 | **CRITICAL** | **SQL Injection & Endpoint de Execução Arbitrária de SQL** | `models.py:28-299`, `app.py:47-79` | Todas as queries em `models.py` concatenam strings diretamente (`"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"`). Além disso, `app.py` expõe `POST /admin/query`, que executa qualquer instrução SQL enviada no JSON (`cursor.execute(query)`). Permite dump/destruição total do banco e bypass de login. |
| 2 | **CRITICAL** | **Credenciais Hardcoded e Exposição da `SECRET_KEY` no `/health`** | `app.py:7-8`, `controllers.py:285-290` | `SECRET_KEY = "minha-chave-super-secreta-123"` e `DEBUG = True` estão fixos no código. Pior: o endpoint público `GET /health` retorna `"secret_key": "minha-chave-super-secreta-123"` diretamente no JSON de resposta. |
| 3 | **CRITICAL** | **Módulos Monolíticos Multi-Domínio (God Files)** | `models.py:1-314`, `controllers.py:1-292` | Um único `models.py` e um único `controllers.py` concentram 4 domínios (Produtos, Usuários, Pedidos e Relatórios), misturando queries SQL, regras de desconto financeiro, validação HTTP e simulação de envio de e-mail/SMS/push. |
| 4 | **CRITICAL** | **Senhas em Texto Puro no Banco e Vazadas na API** | `database.py:75-83`, `models.py:72-131` | Senhas são gravadas sem hash (`admin123`, `123456`) e retornadas em texto aberto nos endpoints `GET /usuarios` e `GET /usuarios/<id>` (`"senha": row["senha"]`). |
| 5 | **HIGH** | **Conexão Global Mutável sem Gerenciamento de Contexto** | `database.py:4-11` | `global db_connection` compartilha uma única conexão SQLite entre threads (`check_same_thread=False`) e mistura conexão, DDL (`CREATE TABLE`) e seed dentro de `get_db()`. |
| 6 | **HIGH** | **Vazamento de Camadas MVC (SQL em Rotas/Controllers e Regra de Negócio no Model)** | `app.py:47-79`, `controllers.py:264-290`, `models.py:235-273` | `app.py` e `controllers.py` (`health_check`) executam SQL direto via `get_db()`, enquanto `models.py` (`relatorio_vendas`) calcula faixas de desconto promocional sobre o faturamento. |
| 7 | **MEDIUM** | **Problema de Queries N+1 na Listagem de Pedidos** | `models.py:171-233` | `get_pedidos_usuario` e `get_todos_pedidos` fazem 1 query para pedidos, 1 query por pedido para `itens_pedido` (`cursor2`) e 1 query por item para buscar o nome em `produtos` (`cursor3`), gerando $1 + N + N \times M$ queries. |
| 8 | **MEDIUM** | **Duplicação de Código (Violação de DRY) e Try/Except Repetitivo** | `models.py:10-40, 171-233`, `controllers.py:5-292` | Serialização de produto triplicada, montagem de pedidos duplicada, validação repetida entre `criar_produto` e `atualizar_produto`, e 15 blocos `try/except Exception as e` idênticos vazando `str(e)`. |
| 9 | **LOW** | **Magic Numbers e Listas de Domínio Hardcoded** | `controllers.py:47-52, 242`, `models.py:257-262` | Limites (`2`, `200`), categorias válidas, status de pedido e faixas de desconto (`10000`, `0.1`, `5000`, `0.05`, `1000`, `0.02`) espalhados pelo código. |
| 10 | **LOW** | **Registro Imperativo de Rotas, Imports Não Usados e Sombreamento de `id`** | `app.py:11-30`, `models.py:2`, `database.py:2`, `controllers.py:14-160` | 16 chamadas manuais `app.add_url_rule` sem `Blueprint`, imports ociosos (`os`, `sqlite3`), variáveis `id` sombreando a built-in `id()` e logs com `print()`. |

---

### 2. Projeto 2 — `ecommerce-api-legacy` (Node.js / Express — LMS API com Checkout)

| # | Severidade | Problema Identificado | Arquivo e Linhas | Justificativa e Impacto Arquitetural |
|---|---|---|---|---|
| 1 | **CRITICAL** | **God Class (`AppManager`) Concentrando Toda a Aplicação** | `src/AppManager.js:4-139` | Uma única classe instancia o SQLite, cria tabelas, roda seeds, registra rotas Express, processa cartão, cria usuários, matricula alunos, gera relatório financeiro e deleta usuários. Zero separação MVC. |
| 2 | **CRITICAL** | **Credenciais de Produção Hardcoded e Cartão de Crédito Exposto em Log** | `src/utils.js:1-7`, `src/AppManager.js:45` | `dbPass: "senha_super_secreta_prod_123"` e `paymentGatewayKey: "pk_live_1234567890abcdef"` hardcoded em `utils.js`. No checkout, `console.log` imprime o número completo do cartão (`cc`) junto com a chave privada `pk_live_...`. |
| 3 | **CRITICAL** | **Criptografia Customizada Quebrada (`badCrypto`)** | `src/utils.js:17-23`, `src/AppManager.js:68` | `badCrypto` faz 10.000 iterações síncronas concatenando os 2 primeiros caracteres da senha em Base64 e trunca em 10 caracteres. Qualquer senha com os mesmos 2 primeiros caracteres gera o mesmo hash, além de bloquear a Event Loop. |
| 4 | **HIGH** | **Callback Hell ("Pyramid of Doom") e Contadores Assíncronos Manuais** | `src/AppManager.js:37-77, 83-128` | 6 níveis de callbacks aninhados no `/api/checkout` (com `const self = this`) e 4 níveis em `/api/admin/financial-report` sincronizados por `coursesPending--` e `enrPending--`. Se uma query falhar, a requisição trava em timeout infinito. |
| 5 | **HIGH** | **Ausência de Integridade Referencial (Registros Órfãos ao Deletar Usuário)** | `src/AppManager.js:131-137` | `DELETE /api/users/:id` remove apenas a linha de `users`, deixando `enrollments` e `payments` órfãos no banco e corrompendo o relatório financeiro (`student: 'Unknown'`). |
| 6 | **HIGH** | **Estado Global Mutável e Cache sem Limite (`globalCache`, `totalRevenue`)** | `src/utils.js:9-15`, `src/AppManager.js:2, 59` | `globalCache` acumula objetos indefinidamente em memória a cada checkout (memory leak), e `totalRevenue` é exportado/importado como estado global mutável órfão. |
| 7 | **MEDIUM** | **Queries N+1 Severas no Relatório Financeiro** | `src/AppManager.js:80-129` | Para listar a receita por curso, faz 1 query em `courses`, $N$ queries em `enrollments`, e para cada matrícula mais 2 queries (`users` e `payments`), totalizando $1 + N + 2M$ consultas SQL. |
| 8 | **MEDIUM** | **Ausência de Middleware Centralizado de Erros e Erros SQL Ignorados** | `src/AppManager.js:57, 92, 104, 106, 133` | Diversos callbacks do SQLite ignoram o parâmetro `err`, podendo causar falhas silenciosas ou encerrar o processo sem resposta HTTP padronizada. |
| 9 | **LOW** | **Nomenclatura Críptica de Variáveis de Uma Letra** | `src/AppManager.js:29-34, 89-106` | Variáveis como `u`, `e`, `p`, `cid`, `cc`, `c`, `enr` prejudicam a legibilidade e manutenção do domínio. |
| 10 | **LOW** | **Respostas Texto Plano Inconsistentes e Magic Literals** | `src/AppManager.js:35-55, 46, 68, 135` | Uso de `res.send("texto")` em vez de JSON estruturado em uma API REST JSON, além de literais mágicos como `"4"` (prefixo de cartão), `"123456"` e `10000`. |

---

### 3. Projeto 3 — `task-manager-api` (Python / Flask — Task Manager API)

| # | Severidade | Problema Identificado | Arquivo e Linhas | Justificativa e Impacto Arquitetural |
|---|---|---|---|---|
| 1 | **CRITICAL** | **Secret Key e Senha SMTP Hardcoded** | `app.py:11-13`, `services/notification_service.py:7-10` | `SECRET_KEY = 'super-secret-key-123'` hardcoded em `app.py` (mesmo com `python-dotenv` instalado) e credenciais `email_user = 'taskmanager@gmail.com'` / `email_password = 'senha123'` fixas em `NotificationService`. |
| 2 | **CRITICAL** | **Hash de Senha Fraco com MD5 sem Salt** | `models/user.py:27-32` | `hashlib.md5(pwd.encode()).hexdigest()` é usado para armazenar e verificar senhas, algoritmo criptograficamente quebrado e vulnerável a colisão e rainbow tables. |
| 3 | **CRITICAL** | **Vazamento do Hash de Senha em `User.to_dict()` e Token Forjável** | `models/user.py:16-25`, `routes/user_routes.py:33, 85, 129, 209-210` | `User.to_dict()` expõe `'password': self.password` em todos os endpoints de usuário e login, e `POST /login` gera um token previsível `'fake-jwt-token-' + str(user.id)`. |
| 4 | **HIGH** | **Camada Controller Ausente — Lógica de Negócio e Queries ORM Presas nas Rotas** | `routes/task_routes.py:11-299`, `routes/user_routes.py:10-211`, `routes/report_routes.py:12-223` | Apesar de ter pastas `models/` e `routes/`, não há camada `controllers/`. As rotas fazem queries diretas (`Task.query`, `db.session`), validações extensas, cálculos estatísticos e misturam relatórios com CRUD de categorias em `report_routes.py`. |
| 5 | **HIGH** | **Código Morto e Métodos de Domínio Ignorados pelas Rotas** | `services/notification_service.py:1-48`, `utils/helpers.py:19-116`, `models/task.py:23-60` | `NotificationService` e quase todo `utils/helpers.py` (`process_task_data`, `validate_email`, `parse_date`, constantes) nunca são usados. As rotas também ignoram `Task.to_dict()`, `Task.is_overdue()`, `Task.validate_status()` e reimplementam tudo manualmente. |
| 6 | **HIGH** | **Problema Severo de Queries N+1 em Tasks, Usuários, Relatórios e Categorias** | `routes/task_routes.py:41-58`, `routes/user_routes.py:22`, `routes/report_routes.py:55-68, 161-164` | `GET /tasks` executa `User.query.get` e `Category.query.get` dentro do loop para cada task; `GET /users` dispara lazy load em `len(u.tasks)`; `GET /reports/summary` e `GET /categories` fazem queries por item dentro de loops `for`. |
| 7 | **MEDIUM** | **Dezenas de Queries `COUNT(*)` Separadas e Full Table Scan em Memória** | `routes/task_routes.py:274-298`, `routes/report_routes.py:15-52` | `GET /reports/summary` executa 14 queries `COUNT(*)` individuais e depois carrega toda a tabela (`Task.query.all()`) na memória RAM para contar tasks atrasadas em loop Python. |
| 8 | **MEDIUM** | **Duplicação Massiva da Regra de Atraso (`overdue`) e Blocos `except:` Genéricos** | `routes/task_routes.py:30-40, 62, 71-80, 137, 204, 236`, `routes/user_routes.py:130, 149, 171-180`, `routes/report_routes.py:34, 132, 186, 207, 221` | O mesmo `if` triplo aninhado de `overdue` aparece 6 vezes no projeto, e há 11 blocos `except:` (bare except) que engolem exceções sem rollback ou log centralizado. |
| 9 | **LOW** | **Uso Intensivo de APIs Depreciadas (`datetime.utcnow()` e `Query.get()`)** | `models/*.py`, `routes/*.py`, `services/notification_service.py`, `utils/helpers.py`, `seed.py` | 19 chamadas a `datetime.utcnow()` (depreciado no Python 3.12+ com `DeprecationWarning`) e 16 chamadas a `Model.query.get(id)` (depreciado no SQLAlchemy 2.0 com `LegacyAPIWarning`). |
| 10 | **LOW** | **Imports Não Utilizados, `type(x) == list` e Conversão `int()` sem Validação na Busca** | `app.py:7`, `routes/task_routes.py:7, 141, 210, 261-264`, `utils/helpers.py:3-7` | Dezenas de imports ociosos (`os, sys, json, time, math, hashlib`), uso de `type(tags) == list` em vez de `isinstance`, e `int(priority)` sem tratamento em `/tasks/search` causando erro 500 se receber string não numérica. |

---

## B) Construção da Skill

### 1. Decisões de Design e Estrutura

A skill `refactor-arch` foi estruturada seguindo o padrão de **Progressive Disclosure** do Antigravity / Gemini (`.agents/skills/refactor-arch/`), separando o fluxo operacional de orquestração (`SKILL.md`) da base de conhecimento técnico em 5 documentos modulares dentro de `references/`:

```text
.agents/skills/refactor-arch/
├── SKILL.md                                   # Orquestrador das 3 fases sequenciais + gate de confirmação
└── references/
    ├── project-analysis.md                    # Área 1: Heurísticas de detecção de linguagem, framework, DB e arquitetura
    ├── anti-patterns-catalog.md               # Área 2: Catálogo de 12 anti-patterns (CRITICAL, HIGH, MEDIUM, LOW) + Deprecated APIs
    ├── audit-report-template.md               # Área 3: Template padronizado do relatório da Fase 2
    ├── mvc-architecture-guidelines.md         # Área 4: Regras da arquitetura MVC alvo e adaptação por arquétipo de projeto
    └── refactoring-playbook.md                # Área 5: Playbook com 11 padrões de transformação de código Antes/Depois
```

### 2. Catálogo de Anti-Patterns Incluídos

O catálogo (`references/anti-patterns-catalog.md`) define **12 anti-patterns** distribuídos nas 4 severidades com sinais concretos de detecção no código:

- **CRITICAL (4)**:
  1. *SQL Injection, Arbitrary Query Execution & Unprotected Destructive Admin Endpoints* (concatenação de strings em SQL, endpoints de execução SQL crua como `/admin/query` e endpoints destrutivos sem autenticação como `/admin/reset-db`)
  2. *Hardcoded Credentials & Secret Exposure* (chaves secretas, senhas de banco/SMTP no código ou vazadas em `/health` e logs)
  3. *God Class / Monolithic Multi-Domain Module* (`AppManager.js`, `models.py` ou `controllers.py` concentrando múltiplos domínios e camadas)
  4. *Plaintext Passwords, Weak Hashing & Sensitive Field Leakage* (senhas sem hash, MD5 sem salt, `badCrypto` em Base64, ou `password`/`senha` expostos em `to_dict()`)
- **HIGH (4)**:
  5. *Fat Routes / Business Logic in Routing or Data Layer* (queries SQL/ORM e regras de negócio dentro das rotas ou cálculos financeiros no Model)
  6. *Callback Hell / Deeply Nested Asynchronous Control Flow* (pirâmide de callbacks aninhados e contadores assíncronos manuais)
  7. *Tight Coupling, Global Mutable State & Lack of Dependency Injection* (`global db_connection`, `globalCache`, `totalRevenue`)
  8. *Missing Referential Integrity & Orphan Records on Delete* (exclusão de entidades pai sem limpar matrículas, pagamentos ou desvincular tasks)
- **MEDIUM (3)**:
  9. *N+1 Query Problem & In-Memory Aggregation* (queries dentro de loops `for`/`forEach` e múltiplos `COUNT(*)` sequenciais)
  10. *Code Duplication (DRY Violation) & Dead Code* (lógica de `overdue`, validação ou serialização copiada enquanto helpers/métodos de Model ficam mortos)
  11. *Missing Centralized Error Handling & Bare Excepts* (`try/except` repetitivo em todo método ou `except:` genérico)
- **LOW (1 agrupando 3 subcategorias com detecção explícita de APIs Depreciadas)**:
  12. *Deprecated APIs, Magic Numbers & Code Hygiene* (`datetime.utcnow()` no Python 3.12+, `Model.query.get()` no SQLAlchemy 2.0, `res.send()` texto plano em API JSON, magic numbers, variáveis de 1 letra e imports não utilizados).

### 3. Como Garantimos que a Skill é Agnóstica de Tecnologia

- **Heurísticas baseadas em manifestos e sinais estruturais**: `project-analysis.md` ensina o agente a inspecionar `requirements.txt`, `pyproject.toml`, `package.json`, `go.mod`, `pom.xml`, `Gemfile` e `composer.json`, inferindo a stack e mapeando tabelas tanto via DDL (`CREATE TABLE`) quanto via ORM (`db.Model`, `__tablename__`).
- **Adaptação ao nível de organização prévio**: `mvc-architecture-guidelines.md` define estratégias distintas para:
  - *Monolito Flat* (`code-smells-project`) → criação completa dos pacotes `config/`, `models/`, `controllers/`, `views/`, `middlewares/`.
  - *Monolito God Class* (`ecommerce-api-legacy`) → decomposição da classe central em módulos CommonJS (`src/config/`, `src/models/`, `src/controllers/`, `src/views/`, `src/middlewares/`) convertendo callbacks do driver para Promises/`async-await`.
  - *Projeto Parcialmente Organizado* (`task-manager-api`) → preservação das pastas válidas (`models/`, `routes/`, `services/`, `utils/`) com introdução das camadas ausentes (`config/`, `controllers/`, `middlewares/`), emagrecimento das rotas e reintegração de código morto.

### 4. Desafios Encontrados e Soluções Aplicadas

1. **Compatibilidade retroativa de senhas e contratos HTTP**: Ao migrar senhas em texto puro (`code-smells-project`) e MD5 (`task-manager-api`) para hashes seguros PBKDF2/Scrypt (`werkzeug.security` e `crypto.scryptSync`), atualizamos os seeds e adicionamos verificação híbrida nos Models para garantir que bancos recém-criados usem hash forte sem quebrar testes de login com as credenciais de exemplo (`admin@loja.com`, `joao@email.com`).
2. **Eliminação de 100% dos `DeprecationWarning` em Python 3.12+ / 3.13+ com SQLite**: Como o SQLite armazena timestamps sem timezone por padrão, substituir `datetime.utcnow()` diretamente por `datetime.now(timezone.utc)` causaria `TypeError: can't compare offset-naive and offset-aware datetimes` ao comparar com `Task.due_date` vindo do banco. Resolvemos isso criando o helper `utc_now()` em `utils/helpers.py` (`datetime.now(timezone.utc).replace(tzinfo=None)`), eliminando a API depreciada e mantendo compatibilidade total com colunas `DateTime` do SQLite.

---

## C) Resultados

### 1. Resumo Consolidado dos Relatórios de Auditoria (Fase 2)

| Projeto | Stack Detectada | CRITICAL | HIGH | MEDIUM | LOW | Total de Findings | Relatório Completo |
|---|---|---:|---:|---:|---:|---:|---|
| **Projeto 1 (`code-smells-project`)** | Python + Flask 3.1.1 | 4 | 4 | 3 | 3 | **14** | [reports/audit-project-1.md](./reports/audit-project-1.md) |
| **Projeto 2 (`ecommerce-api-legacy`)** | Node.js + Express 4.18.2 | 3 | 4 | 2 | 3 | **12** | [reports/audit-project-2.md](./reports/audit-project-2.md) |
| **Projeto 3 (`task-manager-api`)** | Python + Flask 3.0.0 + SQLAlchemy 3.1.1 | 3 | 4 | 3 | 3 | **13** | [reports/audit-project-3.md](./reports/audit-project-3.md) |

---

### 2. Comparação Antes vs. Depois da Estrutura de Diretórios

#### Projeto 1 — `code-smells-project` (Python / Flask)

```text
ANTES (Monolito em 4 arquivos)              DEPOIS (Padrão MVC)
code-smells-project/                        code-smells-project/
├── app.py                                  ├── .agents/skills/refactor-arch/
├── controllers.py                          ├── config/
├── models.py                               │   ├── __init__.py
├── database.py                             │   ├── settings.py
└── requirements.txt                        │   └── database.py
                                            ├── models/
                                            │   ├── __init__.py
                                            │   ├── produto_model.py
                                            │   ├── usuario_model.py
                                            │   └── pedido_model.py
                                            ├── controllers/
                                            │   ├── __init__.py
                                            │   ├── produto_controller.py
                                            │   ├── usuario_controller.py
                                            │   ├── pedido_controller.py
                                            │   └── system_controller.py
                                            ├── views/
                                            │   ├── __init__.py
                                            │   └── routes.py
                                            ├── middlewares/
                                            │   ├── __init__.py
                                            │   └── error_handler.py
                                            ├── app.py (composition root)
                                            └── requirements.txt
```

#### Projeto 2 — `ecommerce-api-legacy` (Node.js / Express)

```text
ANTES (God Class Monolítica)                DEPOIS (Padrão MVC)
ecommerce-api-legacy/                       ecommerce-api-legacy/
├── src/                                    ├── .agents/skills/refactor-arch/
│   ├── app.js                              ├── src/
│   ├── AppManager.js                       │   ├── config/
│   └── utils.js                            │   │   ├── env.js
├── api.http                                │   │   └── database.js
└── package.json                            │   ├── models/
                                            │   │   ├── userModel.js
                                            │   │   ├── courseModel.js
                                            │   │   ├── enrollmentModel.js
                                            │   │   └── reportModel.js
                                            │   ├── controllers/
                                            │   │   ├── checkoutController.js
                                            │   │   ├── reportController.js
                                            │   │   └── userController.js
                                            │   ├── views/
                                            │   │   └── routes.js
                                            │   ├── middlewares/
                                            │   │   └── errorHandler.js
                                            │   └── app.js (composition root)
                                            ├── api.http
                                            └── package.json
```

#### Projeto 3 — `task-manager-api` (Python / Flask + SQLAlchemy)

```text
ANTES (Camadas Incompletas / Fat Routes)    DEPOIS (Padrão MVC Completo)
task-manager-api/                           task-manager-api/
├── app.py                                  ├── .agents/skills/refactor-arch/
├── database.py                             ├── config/
├── seed.py                                 │   ├── __init__.py
├── requirements.txt                        │   └── settings.py
├── models/                                 ├── models/
│   ├── user.py                             │   ├── __init__.py
│   ├── task.py                             │   ├── user.py
│   └── category.py                         │   ├── task.py
├── routes/                                 │   └── category.py
│   ├── task_routes.py (299 linhas)         ├── controllers/
│   ├── user_routes.py (211 linhas)         │   ├── __init__.py
│   └── report_routes.py (223 linhas)       │   ├── task_controller.py
├── services/                               │   ├── user_controller.py
│   └── notification_service.py             │   └── report_controller.py
└── utils/                                  ├── routes/ (View/Routing Layer fina)
    └── helpers.py                          │   ├── __init__.py
                                            │   ├── task_routes.py (48 linhas)
                                            │   ├── user_routes.py (47 linhas)
                                            │   └── report_routes.py (41 linhas)
                                            ├── services/
                                            │   ├── __init__.py
                                            │   └── notification_service.py
                                            ├── middlewares/
                                            │   ├── __init__.py
                                            │   └── error_handler.py
                                            ├── utils/
                                            │   ├── __init__.py
                                            │   └── helpers.py
                                            ├── database.py
                                            ├── seed.py
                                            ├── app.py (composition root)
                                            └── requirements.txt
```

---

### 3. Checklists de Validação por Projeto

#### Checklist — Projeto 1 (`code-smells-project`)
- **Fase 1 — Análise**
  - [x] Linguagem detectada corretamente (`Python`)
  - [x] Framework detectado corretamente (`Flask 3.1.1`)
  - [x] Domínio da aplicação descrito corretamente (`E-commerce API: produtos, usuários, pedidos, relatórios`)
  - [x] Número de arquivos analisados condiz com a realidade (`4 arquivos | ~780 linhas`)
- **Fase 2 — Auditoria**
  - [x] Relatório segue o template definido nos arquivos de referência (`reports/audit-project-1.md`)
  - [x] Cada finding tem arquivo e linhas exatos
  - [x] Findings ordenados por severidade (`CRITICAL` → `HIGH` → `MEDIUM` → `LOW`)
  - [x] Mínimo de 5 findings identificados (`14 findings`: 4 CRITICAL, 4 HIGH, 3 MEDIUM, 3 LOW)
  - [x] Detecção de APIs/padrões legados incluída
  - [x] Skill pausa e pede confirmação antes da Fase 3
- **Fase 3 — Refatoração**
  - [x] Estrutura de diretórios segue padrão MVC (`config/`, `models/`, `controllers/`, `views/`, `middlewares/`, `app.py`)
  - [x] Configuração extraída para módulo de config (`config/settings.py` sem segredos hardcoded)
  - [x] Models criados para abstrair dados (`produto_model.py`, `usuario_model.py`, `pedido_model.py`)
  - [x] Views/Routes separadas para roteamento (`views/routes.py`)
  - [x] Controllers concentram o fluxo da aplicação (`controllers/*_controller.py`)
  - [x] Error handling centralizado (`middlewares/error_handler.py`)
  - [x] Entry point claro (`app.py`)
  - [x] Aplicação inicia sem erros
  - [x] Endpoints originais respondem corretamente (endpoints administrativos perigosos sem autenticação `/admin/query` e `/admin/reset-db` removidos com retorno `404`; `/health` e `/usuarios` não vazam segredos/senhas)

#### Checklist — Projeto 2 (`ecommerce-api-legacy`)
- **Fase 1 — Análise**
  - [x] Linguagem detectada corretamente (`JavaScript / Node.js`)
  - [x] Framework detectado corretamente (`Express 4.18.2`)
  - [x] Domínio da aplicação descrito corretamente (`LMS API com fluxo de Checkout`)
  - [x] Número de arquivos analisados condiz com a realidade (`3 arquivos | ~180 linhas`)
- **Fase 2 — Auditoria**
  - [x] Relatório segue o template definido nos arquivos de referência (`reports/audit-project-2.md`)
  - [x] Cada finding tem arquivo e linhas exatos
  - [x] Findings ordenados por severidade (`CRITICAL` → `HIGH` → `MEDIUM` → `LOW`)
  - [x] Mínimo de 5 findings identificados (`12 findings`: 3 CRITICAL, 4 HIGH, 2 MEDIUM, 3 LOW)
  - [x] Detecção de APIs/padrões legados incluída
  - [x] Skill pausa e pede confirmação antes da Fase 3
- **Fase 3 — Refatoração**
  - [x] Estrutura de diretórios segue padrão MVC (`src/config/`, `src/models/`, `src/controllers/`, `src/views/`, `src/middlewares/`, `src/app.js`)
  - [x] Configuração extraída para módulo de config (`src/config/env.js`)
  - [x] Models criados para abstrair dados (`userModel.js`, `courseModel.js`, `enrollmentModel.js`, `reportModel.js`)
  - [x] Views/Routes separadas para roteamento (`src/views/routes.js`)
  - [x] Controllers concentram o fluxo da aplicação (`checkoutController.js`, `reportController.js`, `userController.js`)
  - [x] Error handling centralizado (`src/middlewares/errorHandler.js`)
  - [x] Entry point claro (`src/app.js`)
  - [x] Aplicação inicia sem erros
  - [x] Endpoints originais respondem corretamente (`/api/checkout`, `/api/admin/financial-report`, `/api/users/:id` com limpeza transacional em cascata)

#### Checklist — Projeto 3 (`task-manager-api`)
- **Fase 1 — Análise**
  - [x] Linguagem detectada corretamente (`Python`)
  - [x] Framework detectado corretamente (`Flask 3.0.0` + `Flask-SQLAlchemy 3.1.1`)
  - [x] Domínio da aplicação descrito corretamente (`Task Manager API`)
  - [x] Número de arquivos analisados condiz com a realidade (`10 arquivos principais | ~1.115 linhas`)
- **Fase 2 — Auditoria**
  - [x] Relatório segue o template definido nos arquivos de referência (`reports/audit-project-3.md`)
  - [x] Cada finding tem arquivo e linhas exatos
  - [x] Findings ordenados por severidade (`CRITICAL` → `HIGH` → `MEDIUM` → `LOW`)
  - [x] Mínimo de 5 findings identificados (`13 findings`: 3 CRITICAL, 4 HIGH, 3 MEDIUM, 3 LOW)
  - [x] Detecção de APIs deprecated incluída (`datetime.utcnow()` no Python 3.12+ e `Model.query.get()` no SQLAlchemy 2.0)
  - [x] Skill pausa e pede confirmação antes da Fase 3
- **Fase 3 — Refatoração**
  - [x] Estrutura de diretórios segue padrão MVC (`config/`, `models/`, `controllers/`, `routes/`, `services/`, `middlewares/`, `utils/`, `app.py`)
  - [x] Configuração extraída para módulo de config (`config/settings.py`)
  - [x] Models criados/refatorados para abstrair dados (`models/user.py`, `models/task.py`, `models/category.py`)
  - [x] Views/Routes separadas apenas para roteamento (`routes/task_routes.py`, `routes/user_routes.py`, `routes/report_routes.py`)
  - [x] Controllers concentram o fluxo da aplicação (`controllers/task_controller.py`, `controllers/user_controller.py`, `controllers/report_controller.py`)
  - [x] Error handling centralizado (`middlewares/error_handler.py`)
  - [x] Entry point claro (`app.py`)
  - [x] Aplicação inicia sem erros (`python seed.py && python app.py`)
  - [x] Endpoints originais respondem corretamente com zero `DeprecationWarning` ou `LegacyAPIWarning`

---

### 4. Logs de Execução e Validação das Aplicações Refatoradas

```text
=== [1/3] Validating Project 1 (code-smells-project) ===
GET  /                         -> 200 OK {"mensagem": "Bem-vindo à API da Loja", "versao": "1.0.0"}
GET  /health                   -> 200 OK {"counts": {"pedidos": 0, "produtos": 10, "usuarios": 3}, "database": "connected", "status": "ok"} (sem vazamento de secret_key)
GET  /produtos                 -> 200 OK (10 produtos listados)
GET  /produtos/busca?q=Notebook -> 200 OK (1 produto encontrado; tentativa de SQL Injection bloqueada com 0 resultados)
POST /produtos                 -> 201 Created {"dados": {"id": 11}, "sucesso": True}
POST /usuarios                 -> 201 Created (senha armazenada com hash seguro scrypt/pbkdf2 e omitida em GET /usuarios)
POST /login                    -> 200 OK (login válido aprovado; tentativa de SQL Injection ' OR '1'='1 bloqueada com 401)
POST /pedidos                  -> 201 Created (transação atômica + baixa de estoque)
GET  /pedidos                  -> 200 OK (consulta única com LEFT JOIN, zero N+1)
GET  /relatorios/vendas        -> 200 OK (métricas agregadas via SQL + desconto calculado no controller)
POST /admin/query              -> 404 Not Found (endpoint arbitrário de SQL removido)
POST /admin/reset-db           -> 404 Not Found (endpoint destrutivo sem autenticação removido)
✓ Project 1 (code-smells-project) ALL ENDPOINTS & SECURITY CHECKS PASSED!

=== [2/3] Validating Project 2 (ecommerce-api-legacy) ===
POST /api/checkout (cartão 4111...) -> 200 OK {"msg": "Sucesso", "enrollment_id": 2}
POST /api/checkout (cartão 5111...) -> 400 Bad Request {"error": "Pagamento recusado"}
GET  /api/admin/financial-report    -> 200 OK [{"course": "Clean Architecture", "revenue": 997, ...}, {"course": "Docker", "revenue": 497, ...}] (1 única query LEFT JOIN)
DELETE /api/users/1                 -> 200 OK {"msg": "Usuário e registros dependentes removidos com sucesso", "deleted_user_id": 1} (exclusão transacional sem órfãos)
✓ Project 2 (ecommerce-api-legacy) ALL ENDPOINTS & INTEGRITY CHECKS PASSED!

=== [3/3] Validating Project 3 (task-manager-api) ===
Seed concluído com sucesso! (3 usuários, 4 categorias, 10 tasks)
GET  /health                   -> 200 OK {"status": "ok"}
GET  /tasks                    -> 200 OK (10 tasks com joinedload de User e Category, zero N+1)
POST /tasks & PUT /tasks/<id>  -> 201 Created / 200 OK
GET  /tasks/search & /stats    -> 200 OK (estatísticas calculadas em 1 query SQL CASE/SUM)
GET  /users & POST /login      -> 200 OK (hash de senha omitido de User.to_dict(), token assinado via HMAC-SHA256)
GET  /reports/summary          -> 200 OK (relatório consolidado sem N+1)
GET/POST/PUT/DELETE /categories -> 200/201 OK (exclusão de categoria desvincula tasks com segurança)
✓ Project 3 (task-manager-api) ALL ENDPOINTS, ZERO DEPRECATION WARNINGS & SECURITY CHECKS PASSED!
```

### 5. Observações sobre o Comportamento da Skill em Stacks Diferentes

- **Python/Flask com SQLite Puro (`code-smells-project`)**: A skill identificou a ausência completa de pacotes e o uso de SQL concatenado manual, priorizando a parametrização (`?`) de todas as queries, o gerenciamento de conexão no contexto `flask.g` e a divisão de `models.py`/`controllers.py` por entidade de domínio.
- **Node.js/Express com SQLite Assíncrono (`ecommerce-api-legacy`)**: A skill reconheceu o idioma específico de Node.js (callbacks `this.db.get/all/run` aninhados dentro da God Class `AppManager`), aplicando o padrão de *Promisification* (`runAsync`, `getAsync`, `allAsync`) no `src/config/database.js` para habilitar controllers `async/await` limpos e substituir `badCrypto` pelo módulo nativo `crypto.scryptSync`.
- **Python/Flask com SQLAlchemy ORM (`task-manager-api`)**: Como já existiam pastas `models/` e `routes/`, a skill não destruiu a estrutura existente; em vez disso, introduziu `controllers/` e `config/`, transformou as rotas de ~250 linhas em adaptadores HTTP finos de ~45 linhas, trocou loops ORM N+1 por `joinedload` e `func.sum(case(...))`, e atualizou as APIs depreciadas do Python 3.12 (`datetime.utcnow`) e SQLAlchemy 2.0 (`Query.get`).

---

## D) Como Executar

### 1. Pré-requisitos

- **Ferramenta Agêntica**: Antigravity IDE / Gemini CLI (com suporte a Custom Skills em `.agents/skills/refactor-arch/`)
- **Python**: `3.11+` (testado em Python 3.13 / 3.14)
- **Node.js**: `18+` (testado em Node.js v23)

### 2. Como Invocar a Skill em Cada Projeto

A skill está instalada em `.agents/skills/refactor-arch/` dentro de cada um dos 3 projetos:

```bash
# Projeto 1 — code-smells-project
cd code-smells-project
# No Antigravity / Gemini CLI, invoque a skill:
# /refactor-arch (ou peça ao agente: "Execute a skill refactor-arch neste projeto")

# Projeto 2 — ecommerce-api-legacy
cd ../ecommerce-api-legacy
# /refactor-arch

# Projeto 3 — task-manager-api
cd ../task-manager-api
# /refactor-arch
```

### 3. Como Rodar e Validar Cada Projeto Refatorado

#### Projeto 1 — `code-smells-project`
```bash
cd code-smells-project
pip install -r requirements.txt
python app.py
# Em outro terminal:
curl http://localhost:5000/health
curl http://localhost:5000/produtos
curl http://localhost:5000/relatorios/vendas
```

#### Projeto 2 — `ecommerce-api-legacy`
```bash
cd ecommerce-api-legacy
npm install
npm start
# Em outro terminal:
curl http://localhost:3000/api/admin/financial-report
curl -X POST http://localhost:3000/api/checkout \
  -H "Content-Type: application/json" \
  -d '{"usr":"Guilherme","eml":"gui@fullcycle.com.br","pwd":"senhaforte","c_id":2,"card":"4111222233334444"}'
```

#### Projeto 3 — `task-manager-api`
```bash
cd task-manager-api
pip install -r requirements.txt
python seed.py
python app.py
# Em outro terminal:
curl http://localhost:5000/health
curl http://localhost:5000/tasks
curl http://localhost:5000/tasks/stats
curl http://localhost:5000/reports/summary
```
