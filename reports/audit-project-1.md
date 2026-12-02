================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:     Flask 3.1.1
Dependencies:  flask==3.1.1, flask-cors==5.0.1
Domain:        E-commerce API (produtos, usuários, pedidos, itens de pedido e relatórios de vendas)
Architecture:  Monolítica — tudo em 4 arquivos na raiz, sem separação real de camadas por domínio
Source files:  4 files analyzed (780 lines of code)
DB tables:     produtos, usuarios, pedidos, itens_pedido
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code

## Summary
CRITICAL: 4 | HIGH: 4 | MEDIUM: 3 | LOW: 3

## Findings

### [CRITICAL] SQL Injection via String Concatenation, Arbitrary SQL & Unprotected Reset Endpoints
File: models.py:28-299, app.py:47-79
Description: Todas as queries em `models.py` concatenam parâmetros diretamente na string SQL (`"SELECT * FROM produtos WHERE id = " + str(id)`, `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"`, `buscar_produtos`, `criar_produto`, `atualizar_produto`, `deletar_produto`, `criar_usuario`, `criar_pedido`, `atualizar_status_pedido`). Além disso, `app.py` expõe os endpoints administrativos não autenticados `POST /admin/query` (linhas 59-79), que executa qualquer instrução SQL enviada no payload JSON (`cursor.execute(query)`), e `POST /admin/reset-db` (linhas 47-57), que apaga todos os registros de todas as tabelas sem nenhuma autenticação.
Impact: Permite leitura, alteração ou destruição total do banco de dados (SQL Injection clássico, execução arbitrária de comandos SQL e wipe completo do banco via HTTP), além de bypass de autenticação no endpoint `/login`.
Recommendation: Substituir todas as concatenações por queries parametrizadas (`cursor.execute("... WHERE id = ?", (id,))`) nos Models, remover o endpoint de execução arbitrária de SQL (`POST /admin/query`) e remover (ou proteger fail-closed com autenticação administrativa forte) o endpoint destrutivo `POST /admin/reset-db`. Todos os endpoints citados devem ser resolvidos na Fase 3.

### [CRITICAL] Hardcoded Credentials & Secret Exposure in Health Endpoint
File: app.py:7-8, controllers.py:285-290
Description: A chave secreta da aplicação (`app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"`) e `DEBUG = True` estão hardcoded em `app.py`. Pior ainda, o endpoint público `GET /health` (`controllers.py:289`) retorna literalmente `"secret_key": "minha-chave-super-secreta-123"` e `"debug": True` no payload JSON de resposta.
Impact: Vazamento direto do segredo criptográfico da aplicação para qualquer cliente que consulte `/health`, comprometendo sessões e tokens.
Recommendation: Extrair todas as configurações sensíveis para `config/settings.py` lendo de variáveis de ambiente (`os.environ.get("SECRET_KEY")`) e remover dados sensíveis do retorno de `/health`.

### [CRITICAL] Monolithic Multi-Domain Modules (God Files)
File: models.py:1-314, controllers.py:1-292
Description: `models.py` concentra acesso a dados, construção de dicionários, cálculos de pedidos e regras de desconto de 4 domínios distintos (Produtos, Usuários, Pedidos e Relatórios) em um único arquivo procedural de 314 linhas. Analogamente, `controllers.py` mistura handlers HTTP, validações de negócio, queries SQL diretas (em `health_check`) e simulação de envio de e-mail/SMS/push para todos os domínios em 292 linhas.
Impact: Viola o Princípio da Responsabilidade Única (SRP), gera alto acoplamento entre domínios e impede testes unitários isolados.
Recommendation: Decompor `models.py` e `controllers.py` em módulos dedicados por domínio dentro dos pacotes `models/` (`produto_model.py`, `usuario_model.py`, `pedido_model.py`) e `controllers/` (`produto_controller.py`, `usuario_controller.py`, `pedido_controller.py`, `system_controller.py`), mantendo as rotas isoladas em `views/routes.py`.

### [CRITICAL] Plaintext Passwords Stored and Returned in User Endpoints
File: database.py:75-83, models.py:72-131
Description: As senhas dos usuários são armazenadas em texto puro no banco (`admin123`, `123456`, `senha123` em `database.py:75-79` e `criar_usuario` em `models.py:122-131`) e são retornadas integralmente nos payloads JSON de `GET /usuarios` e `GET /usuarios/<id>` (`"senha": row["senha"]` em `models.py:83` e `models.py:99`).
Impact: Exposição imediata das credenciais de todos os usuários (incluindo administradores) em qualquer listagem ou consulta de usuário.
Recommendation: Utilizar hashing seguro (`werkzeug.security.generate_password_hash` / `check_password_hash`) ao persistir/autenticar senhas e omitir o campo `senha` na serialização pública do `usuario_model.py`.

### [HIGH] Global Mutable Database Connection Without Thread/Context Management
File: database.py:4-11
Description: O módulo `database.py` mantém uma única conexão SQLite em variável global mutável (`db_connection = None`) compartilhada entre todas as threads com `check_same_thread=False`, misturando gerenciamento de conexão, DDL (`CREATE TABLE`) e seed de dados dentro de `get_db()`.
Impact: Risco de concorrência (`OperationalError: database is locked` ou corrupção de transações concorrentes) e acoplamento direto ao arquivo `loja.db`.
Recommendation: Mover a infraestrutura de banco para `config/database.py`, gerenciando conexões por contexto de requisição (`flask.g`) ou fábrica configurável via `config/settings.py`, separando a inicialização de schema/seed da obtenção de conexão.

### [HIGH] MVC Layer Leakage (Direct SQL in Routes/Controllers & Business Logic in Models)
File: app.py:47-79, controllers.py:264-290, models.py:235-273
Description: `app.py` (linhas 49-55 e 66-76) e `controllers.py` (`health_check`, linhas 266-274) importam `get_db()` e executam queries SQL (`DELETE FROM ...`, `SELECT COUNT(*) ...`) diretamente, violando a camada Model. Em contrapartida, `models.py` (`relatorio_vendas`, linhas 256-263) calcula regras de negócio de faixas de desconto promocional sobre o faturamento.
Impact: Quebra a separação de responsabilidades do padrão MVC, espalhando SQL na camada de apresentação/controle e regras de negócio na camada de persistência.
Recommendation: Restringir todo acesso SQL aos módulos de `models/`, manter a lógica de orquestração e regras de negócio nos `controllers/`, e deixar `views/routes.py` e `app.py` exclusivos para roteamento e composição.

### [HIGH] Non-Atomic Order Creation & Duplicate Product Queries
File: models.py:133-169
Description: Em `criar_pedido`, cada item faz um `SELECT * FROM produtos` no primeiro loop (linha 140) e repete outro `SELECT preco FROM produtos` no segundo loop (linha 155), inserindo pedido, itens e atualizando estoque sem bloco transacional explícito com `rollback` em caso de falha parcial.
Impact: Consultas redundantes ao banco e risco de inconsistência de dados (pedido criado sem itens ou estoque abatido parcialmente em caso de erro).
Recommendation: Reutilizar os dados validados no primeiro passo e encapsular a criação do pedido, inserção de itens e baixa de estoque em uma transação atômica (`with db:` / `rollback` em exceções).

### [HIGH] Inline Notification Side Effects Coupled to Order Controller
File: controllers.py:208-210, controllers.py:247-250
Description: `criar_pedido` e `atualizar_status_pedido` embutem lógica de notificações (e-mail, SMS, push e avisos de logística) via `print()` diretamente no fluxo do controller HTTP.
Impact: Viola o Princípio Aberto/Fechado (OCP) e dificulta substituir ou testar o mecanismo de notificação.
Recommendation: Isolar o despacho de eventos/notificações em função auxiliar estruturada ou camada de serviço/logger desacoplada do parsing HTTP.

### [MEDIUM] Severe N+1 Query Problem in Order Listing Endpoints
File: models.py:171-233
Description: Tanto `get_pedidos_usuario` (linhas 171-201) quanto `get_todos_pedidos` (linhas 203-233) executam 1 query para buscar os pedidos, depois 1 query por pedido para buscar `itens_pedido` (`cursor2.execute`), e dentro dela mais 1 query por item para buscar o nome do produto (`cursor3.execute("SELECT nome FROM produtos...")`).
Impact: Complexidade de banco $O(1 + N + N \times M)$ queries. Para 100 pedidos com 5 itens cada, são executadas 601 queries SQLite em uma única requisição HTTP.
Recommendation: Substituir os loops aninhados de queries por uma única consulta SQL com `LEFT JOIN` entre `pedidos`, `itens_pedido` e `produtos`, agrupando os itens em memória em uma única passagem.

### [MEDIUM] Code Duplication Across Models and Controllers (DRY Violation)
File: models.py:10-40, models.py:171-233, controllers.py:28-91
Description: Mapeamento manual repetitivo das colunas de `produto` em 3 funções diferentes (`get_todos_produtos`, `get_produto_por_id`, `buscar_produtos`), lógica idêntica de montagem de pedidos duplicada entre `get_pedidos_usuario` e `get_todos_pedidos`, e validação manual duplicada entre `criar_produto` e `atualizar_produto`.
Impact: Aumenta o custo de manutenção e causou inconsistência real (`atualizar_produto` esquece de validar `len(nome)` e `categorias_validas` que `criar_produto` valida).
Recommendation: Criar funções auxiliares de serialização (`_row_to_produto`), unificar a consulta de pedidos com filtro opcional e centralizar a validação de produto no controller.

### [MEDIUM] Repetitive Try/Except Boilerplate & Raw Exception Exposure
File: controllers.py:5-292
Description: Todas as 15 funções de `controllers.py` repetem blocos `try ... except Exception as e: return jsonify({"erro": str(e)}), 500`, expondo mensagens internas de exceção (`str(e)`) ao cliente e poluindo a lógica dos controllers.
Impact: Vazamento de detalhes internos de banco/stack trace em erros 500 e duplicação excessiva de código.
Recommendation: Implementar um middleware centralizado de tratamento de erros em `middlewares/error_handler.py` registrado no Flask app.

### [LOW] Legacy Manual Route Registration & Deprecated Patterns
File: app.py:11-30, database.py:23-42
Description: `app.py` registra 16 rotas manualmente via chamadas imperativas `app.add_url_rule(...)` acopladas ao objeto global `app` em vez de utilizar `Blueprint` modular do Flask e o padrão Application Factory (`create_app`).
Impact: Dificulta o versionamento de rotas, modularização da camada View e criação de instâncias isoladas para testes automatizados.
Recommendation: Migrar o roteamento para `views/routes.py` utilizando `flask.Blueprint` e estruturar `app.py` como composition root limpo.

### [LOW] Magic Numbers and Hardcoded Domain Constants
File: controllers.py:47-52, controllers.py:242, models.py:257-262
Description: Valores literais mágicos espalhados pelo código: limites de tamanho de nome (`2`, `200`), lista de categorias válidas (`["informatica", "moveis", ...]`), status de pedido (`["pendente", "aprovado", ...]`) e faixas/percentuais de desconto (`10000`, `0.1`, `5000`, `0.05`, `1000`, `0.02`).
Impact: Reduz a legibilidade e exige alterar múltiplos arquivos quando regras de domínio mudam.
Recommendation: Extrair constantes nomeadas para `config/settings.py` (`CATEGORIAS_VALIDAS`, `STATUS_PEDIDO_VALIDOS`, `DESCONTO_FAIXAS`, `MIN_NOME_LEN`, `MAX_NOME_LEN`).

### [LOW] Unused Imports, Shadowed Built-ins & Debug Print Statements
File: app.py:56, controllers.py:8-250, models.py:2, database.py:2
Description: `os` importado e não utilizado em `database.py:2`; `sqlite3` importado e não utilizado em `models.py:2`; parâmetro/variável `id` sombreando a função built-in `id()` do Python (`controllers.py:14,56,64,98,136,160`); e dezenas de `print()` concatenando strings com `+` usados como log improviso.
Impact: Poluição de saída padrão e alertas de linters.
Recommendation: Remover imports não utilizados, renomear variáveis locais (`produto_id`, `usuario_id`) e usar logging estruturado.

================================
Total: 14 findings
================================
