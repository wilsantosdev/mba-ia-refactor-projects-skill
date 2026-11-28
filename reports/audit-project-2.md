================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js)
Framework:     Express 4.18.2
Dependencies:  express (^4.18.2), sqlite3 (^5.1.6)
Domain:        LMS API com fluxo de Checkout (usuários, cursos, matrículas, pagamentos e relatório financeiro)
Architecture:  Monolítica centrada em God Class (AppManager.js concentra banco, seeds, rotas e regras de negócio)
Source files:  3 files analyzed (180 lines of code)
DB tables:     users, courses, enrollments, payments, audit_logs
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js + Express 4.18.2
Files:   3 analyzed | ~180 lines of code

## Summary
CRITICAL: 3 | HIGH: 4 | MEDIUM: 2 | LOW: 3

## Findings

### [CRITICAL] God Class Anti-Pattern (`AppManager`)
File: src/AppManager.js:4-139
Description: A classe `AppManager` concentra todas as responsabilidades da aplicação em um único arquivo: instanciação do banco SQLite (`constructor`), criação de tabelas DDL e inserção de seed data (`initDb`, linhas 10-23), declaração de todas as rotas Express (`setupRoutes`, linhas 25-138), processamento de pagamento, criação de usuário, matrícula, log de auditoria, relatório financeiro e exclusão de usuários.
Impact: Violação extrema do Princípio da Responsabilidade Única (SRP) e do padrão MVC. É impossível testar regras de negócio, modelos ou rotas isoladamente.
Recommendation: Decompor `AppManager.js` nas camadas MVC: `src/config/database.js` (conexão e seed), `src/models/` (`userModel.js`, `courseModel.js`, `enrollmentModel.js`, `reportModel.js`), `src/controllers/` (`checkoutController.js`, `reportController.js`, `userController.js`) e `src/views/routes.js`.

### [CRITICAL] Hardcoded Production Credentials & Payment Card Exposure in Logs
File: src/utils.js:1-7, src/AppManager.js:45
Description: `src/utils.js` contém credenciais críticas hardcoded diretamente no código-fonte: `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"` e `paymentGatewayKey: "pk_live_1234567890abcdef"`. Além disso, `src/AppManager.js:45` imprime no console o número completo do cartão de crédito do cliente junto com a chave privada do gateway (`console.log(\`Processando cartão \${cc} na chave \${config.paymentGatewayKey}\`)`).
Impact: Vazamento grave de credenciais de produção e violação direta de normas de segurança de dados de pagamento (PCI-DSS).
Recommendation: Extrair as configurações para `src/config/env.js` lendo de `process.env` e jamais registrar números completos de cartão ou chaves secretas em logs.

### [CRITICAL] Broken Custom Cryptography (`badCrypto`) & Weak Default Passwords
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: A função `badCrypto(pwd)` implementa uma pseudo-criptografia insegura e bloqueante que repete 10.000 iterações de codificação Base64 dos primeiros 2 caracteres da senha e trunca em 10 caracteres (o que significa que quaisquer duas senhas com os mesmos 2 primeiros caracteres geram exatamente o mesmo "hash"). Além disso, o usuário seed (`AppManager.js:18`) tem senha `'123'` em texto puro e o checkout usa fallback `'123456'` (`AppManager.js:68`).
Impact: Colisão trivial de hashes (apenas os 2 primeiros bytes da senha são considerados), reversão imediata por ser Base64 sem salt, e bloqueio da Event Loop do Node.js no loop síncrono de concatenação de strings.
Recommendation: Substituir `badCrypto` por hashing criptográfico real com salt utilizando o módulo nativo `crypto.scryptSync` ou `crypto.pbkdf2Sync` em `src/models/userModel.js`.

### [HIGH] Callback Hell ("Pyramid of Doom") & Manual Async Counters
File: src/AppManager.js:37-77, src/AppManager.js:83-128
Description: O endpoint `POST /api/checkout` encadeia 6 níveis de callbacks aninhados do SQLite (`db.get` → `db.get` → `db.run` → `db.run` → `db.run` → `db.run`), usando `const self = this` para contornar a perda de contexto do `this` ao usar `function(err)` para ler `this.lastID`. No endpoint `GET /api/admin/financial-report`, há 4 níveis de callbacks dentro de `forEach` controlados manualmente por contadores mutáveis (`coursesPending--`, `enrPending--`).
Impact: Código extremamente frágil; se uma única query intermediária falhar no relatório financeiro, `enrPending` nunca chega a zero e a requisição HTTP fica pendurada indefinidamente (timeout).
Recommendation: Encapsular os métodos do SQLite em Promises (`runAsync`, `getAsync`, `allAsync`) em `src/config/database.py`/`database.js` e utilizar `async/await` limpo nos Models e Controllers.

### [HIGH] Fat Routes with Inline SQL & Business Rules (Zero MVC Separation)
File: src/AppManager.js:28-138
Description: As rotas Express (`/api/checkout`, `/api/admin/financial-report`, `/api/users/:id`) contêm diretamente as queries SQL, regras de aprovação de cartão (`cc.startsWith("4")`), criação condicional de usuário, cálculo de receita e formatação de resposta, sem nenhuma camada de Model ou Controller.
Impact: Acoplamento total entre o framework HTTP (Express `req`/`res`), regras de domínio de LMS/Checkout e driver SQLite.
Recommendation: Mover as definições de endpoints para `src/views/routes.js`, a orquestração HTTP para `src/controllers/` e toda interação SQL para `src/models/`.

### [HIGH] Missing Referential Integrity & Orphan Records on User Deletion
File: src/AppManager.js:131-137
Description: O endpoint `DELETE /api/users/:id` executa apenas `DELETE FROM users WHERE id = ?` sem remover ou tratar os registros dependentes em `enrollments` e `payments` (como a própria mensagem da resposta admite: `"Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco."`), além de ignorar completamente o parâmetro `err` do callback.
Impact: Deixa matrículas e pagamentos órfãos no banco, corrompendo o relatório financeiro (`/api/admin/financial-report`, que passa a listar estudantes como `'Unknown'`) e silenciando erros de banco.
Recommendation: Executar a exclusão em cascata dentro de uma transação atômica no `userModel.js` (removendo `payments` das matrículas do usuário, `enrollments` do usuário e por fim o registro em `users`).

### [HIGH] Global Mutable State & Unbounded In-Memory Cache (`globalCache`, `totalRevenue`)
File: src/utils.js:9-15, src/AppManager.js:2, src/AppManager.js:59
Description: `src/utils.js` exporta variáveis globais mutáveis (`let globalCache = {}` e `let totalRevenue = 0`), onde `logAndCache` acumula chaves em memória sem limite ou política de expiração, e `totalRevenue` é importado em `AppManager.js:2` sem nunca ser utilizado.
Impact: Vazamento de memória (memory leak) em execuções prolongadas e efeitos colaterais de estado compartilhado entre requisições.
Recommendation: Remover estado global mutável órfão (`totalRevenue`) e encapsular qualquer cache necessário com limite de tamanho ou persistência adequada em `audit_logs`.

### [MEDIUM] Severe N+1 Query Problem in Financial Report Endpoint
File: src/AppManager.js:80-129
Description: `GET /api/admin/financial-report` busca todos os cursos (1 query), para cada curso busca suas matrículas ($N$ queries), e para cada matrícula executa mais 2 queries separadas (`SELECT name, email FROM users` e `SELECT amount, status FROM payments`).
Impact: Executa $1 + N + 2M$ queries SQL para montar um único relatório (onde $N$ é o número de cursos e $M$ o total de matrículas), degradando drasticamente a performance e a ordem determinística do relatório.
Recommendation: Substituir todas as queries em loop por uma única query SQL com `LEFT JOIN` entre `courses`, `enrollments`, `users` e `payments` em `src/models/reportModel.js`.

### [MEDIUM] Absence of Centralized Error Handling & Unhandled Database Errors
File: src/AppManager.js:57-61, src/AppManager.js:92-126, src/AppManager.js:133-136
Description: Vários callbacks do SQLite ignoram o objeto `err` (ex.: `audit_logs` na linha 57, `enrollments` na linha 92, `users` na linha 104, `payments` na linha 106 e `DELETE users` na linha 133), e não há middleware centralizado de erro no Express (`app.js`).
Impact: Falhas de banco passam despercebidas ou derrubam o processo Node.js sem retorno padronizado ao cliente.
Recommendation: Criar `src/middlewares/errorHandler.js` e encaminhar exceções assíncronas via `next(err)`.

### [LOW] Inconsistent Non-JSON Responses & Legacy Callback API Usage
File: src/AppManager.js:35-55, src/AppManager.js:135
Description: Em uma API REST JSON (`app.use(express.json())`), diversos endpoints retornam texto plano via `res.status(...).send("...")` em vez de objetos JSON estruturados (`res.status(...).json({...})`), além de utilizarem a API legada de callbacks com `var self = this` em vez de Promises/`async-await`.
Impact: Quebra clientes de API que esperam `Content-Type: application/json` em respostas de erro e de exclusão.
Recommendation: Padronizar respostas estruturadas e utilizar Promises com `async/await`.

### [LOW] Poor Variable Naming (Single-Letter Identifiers)
File: src/AppManager.js:29-34, src/AppManager.js:89-106
Description: Uso extensivo de variáveis de uma ou duas letras sem semântica clara no checkout e no relatório: `u`, `e`, `p`, `cid`, `cc`, `c`, `enr`.
Impact: Dificulta a leitura e manutenção do fluxo de checkout.
Recommendation: Renomear para identificadores descritivos (`userName`, `email`, `password`, `courseId`, `cardNumber`, `course`, `enrollment`).

### [LOW] Magic Literals & Hardcoded Rules
File: src/AppManager.js:46, src/AppManager.js:68, src/utils.js:19
Description: Prefixos e valores mágicos hardcoded diretamente no fluxo: `"4"` (prefixo de cartão aprovado), `"123456"` (senha padrão), `10000` (iterações), `3000` (porta).
Impact: Regras acopladas a literais mágicos espalhados pelo código.
Recommendation: Extrair constantes semânticas (`APPROVED_CARD_PREFIX = '4'`, `DEFAULT_PORT = 3000`) para a camada de configuração.

================================
Total: 12 findings
================================
