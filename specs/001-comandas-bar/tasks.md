---

description: "Task list for App de Comandas — Bar Baependi"
---

# Tasks: App de Comandas — Bar Baependi

**Input**: Design documents from `/specs/001-comandas-bar/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: incluídos. O documento do projeto exige pytest cobrindo incremento concorrente, preço gravado no item, uma comanda aberta por cliente, pagamento dividido, fiado e pagamento parcial, permissões por papel (403 em cada rota do dono) e resumo do dia com virada de meia-noite. Dentro de cada história, os testes vêm antes da implementação e devem falhar primeiro.

**Organization**: uma fase por história de usuário, na ordem de prioridade da spec. Dentro de cada história, backend antes do app.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependência de tarefa pendente)
- **[Story]**: história de usuário da spec (US1 a US6)
- Referências de campos: `data-model.md` → `entidade.campo`; rotas e códigos de erro: `contracts/api.md`; decisões: `research.md` (D1–D5, R1–R12)

## Path Conventions

- Backend: `backend/app/`, testes em `backend/tests/`
- App: `mobile/src/`, testes em `mobile/tests/`
- Deploy: `deploy/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: criar os projetos e as ferramentas

- [X] T001 Criar a estrutura de pastas do plan.md (`backend/app/{models,schemas,services,financeiro,api}`, `backend/tests/{unit,api,concorrencia}`, `mobile/`, `deploy/`) e um `.gitignore` na raiz (venv, `.env`, `node_modules`, `platforms`, keystore)
- [X] T002 Criar `backend/requirements.txt` (Flask, Flask-SQLAlchemy, SQLAlchemy 2.1, Flask-Migrate, Flask-JWT-Extended, marshmallow, argon2-cffi, Flask-Limiter, PyMySQL, cryptography, python-dotenv, gunicorn, tzdata) e `backend/requirements-dev.txt` (`-r requirements.txt`, pytest, ruff), com versões fixadas conforme plan.md
- [X] T003 [P] Criar `backend/pyproject.toml` com config do ruff (line-length 110, regras E, F, I, B, UP) e do pytest (`testpaths = tests`, marcador `mysql` registrado e excluído por padrão com `-m "not mysql"`)
- [X] T004 [P] Criar `backend/.env.example` com `DATABASE_URL`, `JWT_SECRET_KEY`, `DIA_OPERACIONAL_VIRA_AS=06:00`, `CORS_ORIGINS`, `TEST_DATABASE_URL` (comentado), com instruções de geração do segredo (copiar do README do rhua_bar)
- [X] T005 [P] Criar o projeto NativeScript-Vue 3 com TypeScript em `mobile/` (`ns create mobile --vue --ts`), adicionar Pinia e `@nativescript/secure-storage`, Vitest (`mobile/vitest.config.ts`) e ESLint, com scripts `lint` e `test` em `mobile/package.json`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: app factory, erros, tempo, login mínimo e casca do app, de que todas as histórias dependem

**⚠️ CRITICAL**: nenhuma história começa antes desta fase terminar

### Backend

- [X] T006 Criar `backend/app/config.py` (`Config` lendo `.env`; `TestConfig` com SQLite em memória; `JWT_ACCESS_TOKEN_EXPIRES` 30 min, `JWT_REFRESH_TOKEN_EXPIRES` 30 dias; `DIA_OPERACIONAL_VIRA_AS`), adaptando `rhua_bar/backend/app/config.py` (research.md D1)
- [X] T007 Criar `backend/app/extensions.py` com `db`, `migrate`, `jwt`, `limiter` (Flask-Limiter, storage em memória, key padrão `get_remote_address`) (research.md R6)
- [X] T008 [P] Criar `backend/app/erros.py` com `ErroNegocio(codigo, mensagem, http=422, **extras)` e constantes para todos os códigos da tabela "Códigos de erro" de contracts/api.md
- [X] T009 [P] Criar `backend/app/tempo.py` com `agora_utc()` e `dia_operacional(instante_utc, vira_as) -> date` usando `zoneinfo("America/Sao_Paulo")` (research.md R7)
- [X] T010 [P] Criar `backend/app/texto.py` com `normalizar_nome()` (trim, minúsculas, sem acentos via `unicodedata`) e `normalizar_telefone()` (só dígitos, 10 ou 11, senão `DADOS_INVALIDOS`) (research.md R3)
- [X] T011 [P] Criar `backend/app/schemas/comum.py` com `Dinheiro` (subclasse de `fields.Decimal(as_string=True, places=2)` que recusa mais de duas casas e negativos com `VALOR_INVALIDO`) e helper `carregar(schema, dados)` que converte `ValidationError` em `DADOS_INVALIDOS` com `campos` (research.md D2, D4, D5)
- [X] T012 Criar `backend/app/models/base.py` com `TimestampMixin` (`criado_em`, `atualizado_em` em UTC) e o tipo `Dinheiro = Numeric(10, 2)`; criar `backend/app/models/__init__.py` importando todos os modelos
- [X] T013 Criar `backend/app/models/usuario.py` com `Usuario` (data-model.md: `usuario.nome`, `usuario.usuario`, `usuario.senha_hash`, `usuario.papel`, `usuario.ativo`, `usuario.token_version`) e `TokenRevogado` (data-model.md: `token_revogado.jti`, `token_revogado.usuario_id`, `token_revogado.tipo`, `token_revogado.expira_em`); métodos `definir_senha`/`conferir_senha` com argon2 e rehash (research.md D3)
- [X] T014 Criar `backend/app/permissoes.py` com `PAPEIS = {"dono", "atendente"}` e `@requer_papel(*papeis)` que já inclui `jwt_required()` e levanta `SEM_PERMISSAO` 403, adaptado de `rhua_bar/backend/app/permissions.py` (research.md D1)
- [X] T015 Criar `backend/app/__init__.py` com `create_app(config)`, `ProxyFix`, registro de blueprints, CLI, `GET /api/health`, handlers de erro (`ErroNegocio`, `HTTPException`, 404/405/500 → `{"erro","codigo"}`) e callbacks JWT (identity, `user_lookup_loader` conferindo `ativo` e claim `ver` contra `usuario.token_version`, `token_in_blocklist_loader` em `TokenRevogado`, `expired_token_loader` → `TOKEN_EXPIRADO`, demais → `NAO_AUTENTICADO`/`USUARIO_INATIVO`) (research.md R5)
- [X] T016 Criar `backend/app/services/auth.py` com `autenticar(usuario, senha)` (mesma mensagem `CREDENCIAIS_INVALIDAS` para usuário inexistente ou senha errada) e `emitir_tokens(usuario)` (claims `papel` e `ver`)
- [X] T017 Criar `backend/app/api/auth.py` com `POST /api/auth/login` e `GET /api/auth/me` conforme contracts/api.md, e `backend/app/api/__init__.py` com `register_blueprints`
- [X] T018 Criar `backend/app/cli.py` com `flask criar-dono` (pede nome, usuário e senha com confirmação, mínimo 8 caracteres; nunca senha padrão), adaptado de `rhua_bar/backend/app/cli.py`
- [X] T019 Criar `backend/wsgi.py`, `backend/gunicorn.conf.py` (1 worker `gthread`, 8 threads, bind `127.0.0.1:8020` por env) e iniciar migrations com `flask db init`; gerar e revisar a migration inicial de `usuario` e `token_revogado` em `backend/migrations/versions/`
- [X] T020 Criar `backend/tests/conftest.py` com fixtures `app`, `client`, `criar_usuario(papel)`, `login(papel)` → headers, e `relogio` (monkeypatch de `app.tempo.agora_utc`)
- [X] T021 [P] Testes unitários de `dia_operacional` (22h e 01h do mesmo expediente, virada 05:00 vs 05:30, horário UTC) em `backend/tests/unit/test_tempo.py`
- [X] T022 [P] Testes unitários de `normalizar_nome`, `normalizar_telefone` e do campo `Dinheiro` em `backend/tests/unit/test_texto_dinheiro.py`
- [X] T023 Testes de login, `/me`, `/health` sem token, rota protegida sem token (401 `NAO_AUTENTICADO`) e formato de erro em `backend/tests/api/test_auth_basico.py`

### App

- [X] T024 [P] Criar `mobile/src/domain/dinheiro.ts` (soma, subtração e comparação de strings decimais em centavos inteiros; formatação `R$ 12,50`) e `mobile/src/domain/datas.ts` (UTC → horário de Brasília) com testes em `mobile/tests/domain.test.ts`
- [X] T025 [P] Criar `mobile/src/api/armazenamento.ts` (tokens e URL do servidor no `@nativescript/secure-storage`) atrás de uma interface injetável para testes
- [X] T026 Criar `mobile/src/api/cliente.ts`: `fetch` com Bearer, timeout, erro tipado `ApiErro{codigo, mensagem, extras}`, `SEM_CONEXAO` em falha de rede, e em `TOKEN_EXPIRADO` chama `/auth/refresh` uma vez (com trava para requisições simultâneas) e repete; falha no refresh → evento de logout; testes em `mobile/tests/cliente.test.ts` (FR-036, FR-043)
- [X] T027 Criar `mobile/src/stores/auth.ts` (Pinia: login, logout, `restaurar()`, `usuario`, `ehDono`) e `mobile/src/views/Configuracoes.vue` (URL do servidor)
- [X] T028 Criar `mobile/src/views/Login.vue` e a navegação inicial em `mobile/src/app.ts` (restaura sessão → Comandas, senão Login; sem URL configurada → Configuracoes), com tema de alto contraste e botões grandes em `mobile/src/app.css`
- [X] T029 [P] Criar `mobile/src/components/Aviso.vue` (toast com ação opcional, usado pelo "Desfazer") e `mobile/src/components/ErroConexao.vue` (mensagem clara de sem conexão)

**Checkpoint**: `pytest` verde, `flask db upgrade` do zero, login funcionando pela API e no app

---

## Phase 3: User Story 1 - Abrir comanda e lançar consumo (Priority: P1) 🎯 MVP

**Goal**: abrir comanda por cliente (buscando ou cadastrando na hora) e lançar consumo com um toque por unidade, com dois celulares ao mesmo tempo

**Independent Test**: abrir comanda para um cliente, tocar três vezes em um produto e ver uma linha com quantidade 3 e total correto; em paralelo, 20 toques simultâneos somam exatamente 20 (quickstart.md cenários 1 a 4)

### Tests for User Story 1

- [X] T030 [P] [US1] Testes de busca de cliente (menos de 2 caracteres → `[]`, "jose" acha "José", trecho no meio do nome, inativo fora, limite 15, ordem começa-com → frequência 30 dias → nome, `comanda_aberta_id`) e criação (telefone normalizado, `TELEFONE_DUPLICADO`) em `backend/tests/api/test_clientes_busca.py`
- [X] T031 [P] [US1] Testes de produtos ativos, busca por nome e `mais-vendidos` (só últimos 30 dias, só ativos) em `backend/tests/api/test_produtos_leitura.py`
- [X] T032 [P] [US1] Testes de comanda: abrir por `cliente_id` e por `cliente_nome`, `COMANDA_JA_ABERTA` com `comanda_id`, +1 incrementa a mesma linha, preço gravado no item não muda com o preço do produto, –1 até remover, `PRODUTO_INATIVO` para inativo ausente e +1 permitido em inativo já presente, `evento_item` com usuário e `desfazer`, totais calculados, lista de abertas em `backend/tests/api/test_comandas.py`
- [X] T033 [P] [US1] Testes de concorrência com SQLite em arquivo e threads (20 incrementos simultâneos = 20; dois –1 em quantidade 1 removem uma vez sem negativo; duas aberturas simultâneas criam uma comanda; caminho do `IntegrityError` forçado por monkeypatch), parametrizados para rodar também com `@pytest.mark.mysql` via `TEST_DATABASE_URL`, em `backend/tests/concorrencia/test_itens_concorrentes.py` (research.md R1, R2, R4)

### Implementation for User Story 1

- [X] T034 [P] [US1] Criar `Cliente` em `backend/app/models/cliente.py` (data-model.md: `cliente.nome` com collation `utf8mb4_0900_ai_ci` só no MySQL via `with_variant`, `cliente.nome_busca`, `cliente.telefone`, `cliente.ativo`, `cliente.criado_por_id`)
- [X] T035 [P] [US1] Criar `Produto` em `backend/app/models/produto.py` (data-model.md: `produto.nome`, `produto.nome_busca`, `produto.preco`, `produto.categoria`, `produto.ativo`)
- [X] T036 [P] [US1] Criar `Comanda`, `ItemComanda` e `EventoItem` em `backend/app/models/comanda.py` (data-model.md: `comanda.cliente_id`, `comanda.status`, `comanda.cliente_aberta_id`, `comanda.aberta_por_id`, `comanda.aberta_em`, `comanda.fechada_por_id`, `comanda.fechada_em`, `comanda.dia_operacional`, `comanda.reaberta_por_id`, `comanda.reaberta_em`; `item_comanda.comanda_id`, `item_comanda.produto_id`, `item_comanda.quantidade`, `item_comanda.preco_unitario`; `evento_item.comanda_id`, `evento_item.produto_id`, `evento_item.delta`, `evento_item.desfazer`, `evento_item.usuario_id`)
- [X] T037 [US1] Gerar e revisar a migration de `cliente`, `produto`, `comanda`, `item_comanda`, `evento_item` (conferir os `UNIQUE` e o índice de `nome_busca`) em `backend/migrations/versions/`
- [X] T038 [P] [US1] Criar schemas em `backend/app/schemas/clientes.py`, `backend/app/schemas/produtos.py` e `backend/app/schemas/comandas.py` com os formatos `Cliente`, `ClienteBusca`, `Produto`, `ComandaResumo` e `Comanda` de contracts/api.md
- [X] T039 [US1] Implementar `backend/app/services/clientes.py`: `buscar(termo)` (research.md R3) e `criar(nome, telefone, usuario)` com `TELEFONE_DUPLICADO`
- [X] T040 [P] [US1] Implementar `backend/app/services/produtos.py`: `listar(q, ativos)` e `mais_vendidos(limite)` sobre `item_comanda` de comandas dos últimos 30 dias
- [X] T041 [US1] Implementar `backend/app/services/comandas.py`: `abrir(cliente_id | nome+telefone)` com `cliente_aberta_id` e tratamento de `IntegrityError` → `COMANDA_JA_ABERTA` (research.md R2); `incrementar` e `decrementar` com `with_for_update()` na comanda e UPDATE → INSERT → retry em savepoint (research.md R1); `COMANDA_FECHADA`; registro em `EventoItem`; `detalhar(id)` com subtotais e total em `Decimal`; `listar_abertas()`
- [X] T042 [US1] Criar blueprints `backend/app/api/clientes.py` (`GET /busca`, `POST /`), `backend/app/api/produtos.py` (`GET /`, `GET /mais-vendidos`) e `backend/app/api/comandas.py` (`GET /?status=aberta`, `POST /`, `GET /<id>`, `POST /<id>/itens`, `PATCH /<id>/itens/<produto_id>`) para todos os papéis, conforme contracts/api.md
- [X] T043 [US1] Criar `flask seed` em `backend/app/cli.py` (produtos de exemplo por categoria e um atendente de exemplo com senha pedida no terminal)
- [X] T044 [P] [US1] Criar `mobile/src/api/comandas.ts`, `mobile/src/api/clientes.ts` e `mobile/src/api/produtos.ts` (funções tipadas sobre `cliente.ts`) com tipos em `mobile/src/api/tipos.ts`
- [X] T045 [P] [US1] Criar `mobile/src/domain/debounce.ts` (300 ms, cancela a busca anterior) com teste em `mobile/tests/debounce.test.ts`
- [X] T046 [US1] Criar `mobile/src/stores/comandas.ts` (lista de abertas, comanda atual, adicionar, +1/–1, desfazer)
- [X] T047 [US1] Criar `mobile/src/views/Comandas.vue`: grade de cartões com nome e total, botão grande "+ Nova comanda", recarrega ao voltar à tela e com puxar para atualizar (FR-010)
- [X] T048 [US1] Criar `mobile/src/views/NovaComanda.vue`: busca com debounce a partir de 2 letras, telefone ao lado do nome, marca "comanda aberta" e leva direto a ela, opção "+ Cadastrar 'texto'" com telefone opcional; trata `COMANDA_JA_ABERTA` abrindo a existente
- [X] T049 [US1] Criar `mobile/src/views/Comanda.vue`: itens com + e –, total fixo no rodapé, botões "Adicionar" e "Fechar", atualização ao puxar, tela atualizada ao receber `COMANDA_FECHADA`
- [X] T050 [US1] Criar `mobile/src/views/AdicionarProduto.vue`: grade dos mais vendidos e busca por nome; cada toque soma 1 e mostra `Aviso` com "Desfazer" por 5 s (chama `PATCH delta -1, desfazer: true`) (FR-009, SC-001)

**Checkpoint**: US1 funciona sozinha, pela API e no celular

---

## Phase 4: User Story 2 - Fechar comanda com uma ou mais formas de pagamento (Priority: P1)

**Goal**: fechar a comanda com uma ou mais formas do cadastro, com troco, bloqueio após fechar e reabertura só pelo dono

**Independent Test**: fechar uma comanda de R$ 50,00 com R$ 30,00 em Pix e R$ 20,00 em dinheiro; ela fica fechada com dois pagamentos e recusa novos itens (quickstart.md cenários 5 a 7 e 10)

### Tests for User Story 2

- [X] T051 [P] [US2] Testes de fechamento: pagamento dividido, `PAGAMENTO_DIFERENTE_DO_TOTAL` com `falta`/`sobra`, `COMANDA_VAZIA`, troco só em dinheiro (`FORMA_INVALIDA` fora dele), `FORMA_INATIVA`, item após fechar → `COMANDA_FECHADA`, fechar duas vezes, `dia_operacional` gravado em `backend/tests/api/test_fechamento.py`
- [X] T052 [P] [US2] Testes de reabertura: dono reabre, pagamentos estornados somem da resposta, registro de quem e quando, atendente → `SEM_PERMISSAO`, `COMANDA_ABERTA` ao reabrir aberta, e o cliente não pode ter outra comanda aberta ao reabrir (`COMANDA_JA_ABERTA`) em `backend/tests/api/test_reabertura.py`
- [X] T053 [P] [US2] Testes do cadastro de formas: carga inicial, criar "Voucher" (`tipo = outro`), renomear Dinheiro, `FORMA_ESPECIAL` ao desativar Dinheiro/Fiado, `NOME_DUPLICADO` sem diferenciar acentos, inativa fora de `?ativas=1` e presente em pagamento antigo, atendente → 403 em POST/PATCH em `backend/tests/api/test_formas_pagamento.py`

### Implementation for User Story 2

- [X] T054 [P] [US2] Criar `FormaPagamento` e `PagamentoComanda` em `backend/app/models/financeiro.py` (data-model.md: `forma_pagamento.nome`, `forma_pagamento.tipo`, `forma_pagamento.tipo_especial`, `forma_pagamento.ordem`, `forma_pagamento.ativo`; `pagamento_comanda.comanda_id`, `pagamento_comanda.forma_pagamento_id`, `pagamento_comanda.valor`, `pagamento_comanda.valor_entregue`, `pagamento_comanda.dia_operacional`, `pagamento_comanda.registrado_por_id`, `pagamento_comanda.estornado_em`, `pagamento_comanda.estornado_por_id`)
- [X] T055 [US2] Gerar e revisar a migration de `forma_pagamento` e `pagamento_comanda`, incluindo a carga inicial das cinco formas como migration de dados, em `backend/migrations/versions/`
- [X] T056 [P] [US2] Implementar `backend/app/financeiro/formas_pagamento.py` (listar, criar, alterar, regra de especiais e de nome único), adaptado de `rhua_bar/backend/app/cadastros.py` (research.md D1, R10)
- [X] T057 [US2] Implementar `fechar(comanda_id, pagamentos, usuario)` e `reabrir(comanda_id, usuario)` em `backend/app/services/comandas.py`, com lock da comanda, estorno em vez de exclusão e retorno do `troco` (research.md R8; a checagem `FIADO_JA_PAGO` entra na US4)
- [X] T058 [US2] Criar `backend/app/schemas/financeiro.py` (`Forma`, entrada de pagamentos) e blueprints `backend/app/api/formas_pagamento.py` e as rotas `POST /comandas/<id>/fechar` e `POST /comandas/<id>/reabrir` (`@requer_papel("dono")`) em `backend/app/api/comandas.py`
- [X] T059 [P] [US2] Criar `mobile/src/api/formasPagamento.ts` e as funções `fechar`/`reabrir` em `mobile/src/api/comandas.ts`
- [X] T060 [US2] Criar `mobile/src/views/Fechar.vue`: total, botões das formas ativas, divisão em várias formas com "falta R$ X" em tempo real (via `domain/dinheiro.ts`), campo "valor entregue" e troco para dinheiro, mensagem de `PAGAMENTO_DIFERENTE_DO_TOTAL`
- [X] T061 [US2] Adicionar "Reabrir" na `mobile/src/views/Comanda.vue` para comanda fechada, visível só quando `ehDono`

**Checkpoint**: US1 + US2 = MVP operacional do balcão

---

## Phase 5: User Story 3 - Login e permissões por papel (Priority: P1)

**Goal**: sessão longa e segura, revogação, limite de tentativas, gestão de usuários pelo dono e 403 garantido no servidor

**Independent Test**: atendente logado não executa nenhuma rota do dono (403 `SEM_PERMISSAO` em todas); logout invalida o token; 6º login errado no minuto → 429 (quickstart.md cenários 8, 14, 15)

### Tests for User Story 3

- [ ] T062 [P] [US3] Testes de sessão: refresh com rotação (refresh antigo revogado), logout revoga access e refresh, trocar senha e desativar usuário invalidam sessões ativas (`USUARIO_INATIVO`), `TOKEN_EXPIRADO` com access vencido em `backend/tests/api/test_sessao.py`
- [ ] T063 [P] [US3] Teste de limite de login (5/min por IP e por usuário → 429 `MUITAS_TENTATIVAS`) em `backend/tests/api/test_limite_login.py`
- [ ] T064 [P] [US3] Testes de usuários: criar, `NOME_DUPLICADO`, senha curta, mudar papel, `ULTIMO_DONO`, senha nunca serializada em `backend/tests/api/test_usuarios.py`
- [ ] T065 [US3] Teste parametrizado que percorre todas as rotas marcadas D em contracts/api.md com token de atendente e espera 403 `SEM_PERMISSAO`, e um teste que falha se alguma rota registrada no app não tiver papel declarado, em `backend/tests/api/test_permissoes.py` (SC-007; atualizar a lista a cada história nova)

### Implementation for User Story 3

- [ ] T066 [US3] Implementar `POST /api/auth/refresh` (rotação) e `POST /api/auth/logout` em `backend/app/api/auth.py` e as funções `renovar` e `revogar` em `backend/app/services/auth.py` (data-model.md: `token_revogado.jti`, `token_revogado.tipo`, `token_revogado.expira_em`) (research.md R5)
- [ ] T067 [US3] Aplicar `limiter.limit("5/minute")` por IP e por `usuario` do corpo em `/auth/login`, com handler 429 → `MUITAS_TENTATIVAS`, em `backend/app/api/auth.py` (research.md R6)
- [ ] T068 [US3] Implementar `backend/app/services/usuarios.py` (criar, alterar, desativar, trocar senha incrementando `usuario.token_version`, regra `ULTIMO_DONO`) (data-model.md: `usuario.usuario`, `usuario.papel`, `usuario.ativo`, `usuario.token_version`), `backend/app/schemas/usuarios.py` e `backend/app/api/usuarios.py` (só dono)
- [ ] T069 [US3] Adicionar `flask limpar-tokens` (apaga `token_revogado` com `expira_em` passado) em `backend/app/cli.py`
- [ ] T070 [US3] Ligar o logout em `mobile/src/stores/auth.ts` (chama `/auth/logout` com o refresh e limpa o secure storage) e criar o menu do dono escondido para atendente em `mobile/src/components/MenuDono.vue`
- [ ] T071 [US3] Criar `mobile/src/views/Usuarios.vue` (listar, criar, trocar papel e senha, desativar) e `mobile/src/api/usuarios.ts`

**Checkpoint**: todas as histórias P1 completas

---

## Phase 6: User Story 4 - Controle de fiado (Priority: P2)

**Goal**: o fiado vira saldo do cliente; o dono vê quem deve e registra pagamentos parciais ou totais

**Independent Test**: fechar uma comanda de R$ 80,00 em fiado, receber R$ 30,00 em Pix, ver saldo de R$ 50,00; pagamento de R$ 60,00 é recusado (quickstart.md cenário 9)

### Tests for User Story 4

- [ ] T072 [P] [US4] Testes de fiado: saldo após fechar com fiado (inclusive dividido com outra forma), lista só com saldo > 0 em ordem decrescente, detalhe com comandas e pagamentos, pagamento parcial e total, `VALOR_ACIMA_DO_SALDO` com `saldo`, `FORMA_INVALIDA` ao pagar fiado com fiado, `dia_operacional` do recebimento, troco em dinheiro, atendente → 403, em `backend/tests/api/test_fiado.py`
- [ ] T073 [P] [US4] Testes de reabertura com fiado: sem pagamento de fiado reabre e zera; com pagamento que deixaria saldo negativo → `FIADO_JA_PAGO` em `backend/tests/api/test_reabertura_fiado.py`
- [ ] T074 [P] [US4] Teste de concorrência: dois pagamentos de fiado simultâneos que juntos excedem o saldo → só um aceito, em `backend/tests/concorrencia/test_fiado_concorrente.py` (também com `@pytest.mark.mysql`)

### Implementation for User Story 4

- [ ] T075 [P] [US4] Criar `PagamentoFiado` em `backend/app/models/financeiro.py` (data-model.md: `pagamento_fiado.cliente_id`, `pagamento_fiado.forma_pagamento_id`, `pagamento_fiado.valor`, `pagamento_fiado.valor_entregue`, `pagamento_fiado.dia_operacional`, `pagamento_fiado.registrado_por_id`) e gerar/revisar a migration em `backend/migrations/versions/`
- [ ] T076 [US4] Implementar `backend/app/services/fiado.py`: `saldo(cliente_id)` derivado (data-model.md: seção "Saldo de fiado"), `listar_devedores()`, `detalhar(cliente_id)` e `receber(cliente_id, forma, valor, valor_entregue, usuario)` com `with_for_update()` no cliente
- [ ] T077 [US4] Acrescentar a checagem `FIADO_JA_PAGO` em `reabrir` de `backend/app/services/comandas.py` usando `fiado.saldo` (research.md R8)
- [ ] T078 [US4] Criar `backend/app/schemas/fiado.py` e blueprint `backend/app/api/fiado.py` (`GET /api/fiado`, `POST /api/fiado/<cliente_id>/pagamentos`) e a rota `GET /api/clientes/<id>/fiado` em `backend/app/api/clientes.py`, todos só dono
- [ ] T079 [P] [US4] Criar `mobile/src/api/fiado.ts`
- [ ] T080 [US4] Criar `mobile/src/views/Fiados.vue` (devedores com saldo) e `mobile/src/views/FiadoCliente.vue` (comandas penduradas, pagamentos recebidos e "Receber pagamento" com forma, valor e troco) (SC-006)

**Checkpoint**: fiado completo, independente das US5 e US6

---

## Phase 7: User Story 5 - Resumo do dia e caixa (Priority: P2)

**Goal**: abrir e fechar o caixa com conferência da gaveta e ver o resumo do dia operacional

**Independent Test**: comandas fechadas às 22h e à 01h aparecem no mesmo dia; caixa aberto com R$ 100,00, R$ 80,00 recebidos em dinheiro e R$ 185,00 contados → sobra de R$ 5,00 (quickstart.md cenários 11 a 13)

### Tests for User Story 5

- [ ] T081 [P] [US5] Testes do resumo do dia: virada de meia-noite e de 05:00/05:30, `total_vendido` inclui fiado, `por_forma`, `fiado_lancado`, `fiado_recebido` por forma, produtos por quantidade e valor, comandas abertas de qualquer dia, estornados fora, soma de `por_forma` = `total_vendido` ao centavo (SC-004), atendente → 403, em `backend/tests/api/test_relatorio_dia.py`
- [ ] T082 [P] [US5] Testes do caixa: abrir com troco, `CAIXA_JA_ABERTO` com `caixa_id`, esperado = troco + dinheiro de comandas e fiado, fechar com sobra e com falta, `desatualizado` após pagamento em dinheiro depois do fechamento, pagamentos anteriores à abertura entram, comanda fecha sem caixa, reabrir só dono, atendente não vê sobra/falta de dias anteriores, dia anterior aberto aparece como não conferido, em `backend/tests/api/test_caixa.py`

### Implementation for User Story 5

- [ ] T083 [P] [US5] Criar `Caixa` em `backend/app/models/financeiro.py` (data-model.md: `caixa.dia_operacional`, `caixa.status`, `caixa.troco_inicial`, `caixa.aberto_por_id`, `caixa.aberto_em`, `caixa.valor_contado`, `caixa.esperado_no_fechamento`, `caixa.diferenca`, `caixa.observacao`, `caixa.fechado_por_id`, `caixa.fechado_em`, `caixa.reaberto_por_id`, `caixa.reaberto_em`) e gerar/revisar a migration em `backend/migrations/versions/`
- [ ] T084 [US5] Implementar `backend/app/services/caixa.py`: `atual()`, `abrir(troco)`, `esperado(dia)`, `fechar(id, contado, observacao)`, `reabrir(id)`, `historico(de, ate)` (research.md R9)
- [ ] T085 [US5] Implementar `backend/app/financeiro/relatorio_dia.py` com a agregação em SQL (somas em `Decimal`, no estilo do DRE de `rhua_bar/backend/app/api/relatorios.py`, sem float) e `backend/app/services/relatorios.py` montando o JSON de contracts/api.md, incluindo o caixa do dia
- [ ] T086 [US5] Criar `backend/app/schemas/caixa.py` e blueprints `backend/app/api/caixa.py` (`atual`, `abrir`, `fechar` para todos; `reabrir` e histórico só dono, com campos ocultos para atendente conforme contracts/api.md) e `backend/app/api/relatorios.py` (`GET /api/relatorios/dia`, só dono); acrescentar as rotas D em `backend/tests/api/test_permissoes.py`
- [ ] T087 [P] [US5] Criar `mobile/src/api/caixa.ts` e `mobile/src/api/relatorios.ts`
- [ ] T088 [US5] Criar `mobile/src/views/Caixa.vue` (abrir com troco; fechar com valor contado e observação; mostra esperado e sobra/falta ao fechar) e o aviso "caixa do dia não aberto" no topo de `mobile/src/views/Comandas.vue` (FR-050)
- [ ] T089 [US5] Criar `mobile/src/views/ResumoDia.vue` (seletor de dia, totais, por forma, fiado lançado e recebido, produtos, comandas abertas, bloco do caixa com destaque para falta e "não conferido")

**Checkpoint**: o dono deixa de usar o caderno (SC-005)

---

## Phase 8: User Story 6 - Cadastros do dono (Priority: P3)

**Goal**: o dono mantém produtos, clientes e formas de pagamento sem apagar nada com histórico

**Independent Test**: criar um produto, mudar o preço, desativar e conferir que some da tela de adicionar e continua nas comandas antigas

### Tests for User Story 6

- [ ] T090 [P] [US6] Testes de produtos: criar, `NOME_DUPLICADO` sem diferenciar acentos, preço ≤ 0 → `VALOR_INVALIDO`, alterar preço não muda itens antigos, desativar some de `ativos=1` e fica nas comandas, não existe DELETE (405), categorias distintas, atendente → 403, em `backend/tests/api/test_produtos_cadastro.py`
- [ ] T091 [P] [US6] Testes de clientes: lista paginada com filtro, editar nome atualiza `nome_busca`, `TELEFONE_DUPLICADO` com máscara diferente, desativar some da busca e continua no fiado e no histórico, comanda aberta de cliente desativado continua operável, homônimos diferenciados pelo telefone, atendente → 403, em `backend/tests/api/test_clientes_cadastro.py`

### Implementation for User Story 6

- [ ] T092 [US6] Implementar criar/alterar e `categorias()` em `backend/app/services/produtos.py` e as rotas `POST /`, `PATCH /<id>`, `GET /categorias` (só dono) em `backend/app/api/produtos.py` (data-model.md: `produto.nome`, `produto.nome_busca`, `produto.preco`, `produto.categoria`, `produto.ativo`)
- [ ] T093 [US6] Implementar `listar(q, ativo, pagina)` e `alterar(id, ...)` em `backend/app/services/clientes.py` e as rotas `GET /` e `PATCH /<id>` (só dono) em `backend/app/api/clientes.py` (data-model.md: `cliente.nome`, `cliente.nome_busca`, `cliente.telefone`, `cliente.ativo`); acrescentar as rotas D de US6 em `backend/tests/api/test_permissoes.py`
- [ ] T094 [US6] Criar `mobile/src/views/Produtos.vue` (lista por categoria, criar, editar preço e categoria com sugestões, ativar/desativar)
- [ ] T095 [US6] Criar `mobile/src/views/Clientes.vue` (busca, lista paginada, editar nome e telefone, desativar)
- [ ] T096 [US6] Criar `mobile/src/views/FormasPagamento.vue` (criar, renomear, ordenar, desativar; Dinheiro e Fiado sem opção de desativar)

**Checkpoint**: todas as histórias completas e independentes

---

## Phase 9: Polish & Cross-Cutting Concerns

- [ ] T097 [P] Criar `deploy/baependi-api.service` (systemd, `127.0.0.1:8020`, `.env` do backend), adaptado de `rhua_bar/backend/deploy/adm-rhua.service` (research.md R12)
- [ ] T098 [P] Criar `deploy/nginx-baependi.conf` (proxy para 8020, `X-Forwarded-For`/`Proto`, só `/api`, HTTPS com certbot para `baependi.edasolutions.com.br`)
- [ ] T099 [P] Criar `deploy/backup-mysql.sh` (`mysqldump --single-transaction` diário, gzip, retenção de 14 dias em `/var/backups/baependi/`) e a linha de cron, mais um cron diário de `flask limpar-tokens`
- [ ] T100 Escrever `deploy/DEPLOY.md` passo a passo (banco e usuário MySQL, venv, `.env`, `flask db upgrade`, `flask criar-dono`, systemd, Nginx, certbot, backup, restauração de teste, atualização de versão)
- [ ] T101 Configurar o build de release do APK (keystore fora do repositório, `ns build android --release`, URL de produção como padrão) e escrever `mobile/INSTALACAO.md` (instalar o APK nos dois celulares sem loja)
- [ ] T102 [P] Ajustar acessibilidade e uso com uma mão em todas as telas de `mobile/src/views/` (alvos de toque ≥ 48 dp, contraste AA, fonte grande) e revisar mensagens de erro por código em `mobile/src/api/mensagens.ts` (FR-042)
- [ ] T103 [P] Atualizar `README.md` e `CLAUDE.md` com comandos de build, lint, teste (inclusive teste único e `-m mysql`) e a arquitetura real
- [ ] T104 Rodar `ruff check`, `ruff format --check`, `pytest`, `pytest -m mysql`, `npm run lint`, `npm run test` e `flask db upgrade` num banco vazio; executar os cenários de quickstart.md e registrar o resultado

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: sem dependências
- **Foundational (Phase 2)**: depende do Setup; bloqueia todas as histórias
- **US1 (Phase 3)**: depende só da Foundational
- **US2 (Phase 4)**: depende da US1 (fecha comandas que a US1 cria)
- **US3 (Phase 5)**: depende só da Foundational; pode rodar em paralelo com US1/US2. O teste de permissões (T065) é ampliado em US5 e US6
- **US4 (Phase 6)**: depende da US2 (fiado é uma forma de pagamento no fechamento)
- **US5 (Phase 7)**: depende da US2; usa dados da US4 se existirem (fiado recebido vale zero sem ela)
- **US6 (Phase 8)**: depende da US1 (modelos de produto e cliente)
- **Polish (Phase 9)**: depois das histórias desejadas

```text
Setup → Foundational ─┬─► US1 ─► US2 ─┬─► US4
                      │        │      └─► US5
                      │        └─► US6
                      └─► US3
```

### Within Each User Story

- Testes escritos e falhando antes da implementação
- Modelos → migration → services → schemas/rotas → app
- Ao fim de cada história: `pytest` verde, `ruff` limpo, `flask db upgrade` do zero e commit

### Parallel Opportunities

- Setup: T003, T004 e T005 em paralelo
- Foundational: T008 a T011 em paralelo; T021, T022 em paralelo; T024, T025 e T029 (app) em paralelo com o backend
- Em cada história, todas as tarefas de teste [P] em paralelo, e os modelos [P] em paralelo
- US3 inteira em paralelo com US1 → US2; depois de US2, US4 e US5 em paralelo; US6 em paralelo com US2 em diante
- Tarefas de app [P] (`mobile/src/api/*.ts`) em paralelo com as rotas do backend, já que seguem contracts/api.md

---

## Parallel Example: User Story 1

```bash
# Testes de US1 juntos:
Task: "Testes de busca de cliente em backend/tests/api/test_clientes_busca.py"
Task: "Testes de produtos em backend/tests/api/test_produtos_leitura.py"
Task: "Testes de comanda em backend/tests/api/test_comandas.py"
Task: "Testes de concorrência em backend/tests/concorrencia/test_itens_concorrentes.py"

# Modelos de US1 juntos:
Task: "Cliente em backend/app/models/cliente.py"
Task: "Produto em backend/app/models/produto.py"
Task: "Comanda, ItemComanda, EventoItem em backend/app/models/comanda.py"
```

---

## Implementation Strategy

### MVP First

1. Setup + Foundational
2. US1 (lançar consumo) e US2 (fechar): juntas substituem a folha de papel no balcão
3. **Parar e validar** com os cenários 1 a 7 de quickstart.md, num celular real
4. Instalar para teste com o dono

### Incremental Delivery

1. US3: sessão longa, logout e usuários (antes de entregar ao atendente)
2. US4 e US5: substituem o caderno (fiado, caixa e resumo)
3. US6: manutenção dos cadastros
4. Polish: deploy em produção e APK de release

### Relação com as fases do plano

O plan.md descreve a ordem "backend todo, depois app". Esta lista entrega por história, backend e app juntos. Se preferir seguir as fases do plano, execute primeiro todas as tarefas de backend das Phases 2 a 8 (fases 2 a 5 do plano) e depois as de `mobile/` (fases 6 e 7); as dependências acima continuam valendo.

---

## Notes

- [P] = arquivos diferentes, sem dependência pendente
- Cada migration gerada por `flask db migrate` deve ser revisada à mão (tipos `Numeric(10,2)`, `UNIQUE`, collation, carga de dados)
- Nunca usar float com dinheiro, nem no app: `domain/dinheiro.ts` trabalha em centavos inteiros
- Commits pequenos, um por tarefa ou grupo de tarefas [P]
