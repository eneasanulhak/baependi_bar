# Research: App de Comandas — Bar Baependi

**Feature**: `001-comandas-bar` | **Date**: 2026-12-01 | **Plan**: [plan.md](plan.md)

Cada item traz a decisão, o porquê e o que foi descartado. Os itens D1 a D5 foram decididos pelo usuário em 2026-12-01 (Fase 1). Os demais resolvem as incógnitas técnicas da spec.

## Decisões do usuário (Fase 1)

### D1. Reaproveitamento do rhua_bar: copiar e adaptar

- **Decision**: copiar para o Baependi os padrões do rhua_bar e adaptá-los, sem pacote compartilhado. Vêm de lá:
  - o cadastro de formas de pagamento e a regra "item em uso é inativado, não excluído" (`app/cadastros.py`, `CadastroMixin` em `app/models.py`);
  - o desenho de permissões com uma tabela papel → capacidades e um decorator (`app/permissions.py`), renomeado para `@requer_papel` / `@requer_permissao`;
  - os callbacks de JWT e o tratamento de erros centralizado (`app/__init__.py`), adaptados para `{"erro", "codigo"}`;
  - o relatório agregado no servidor, no estilo do DRE (`api/relatorios.py`), mas calculado sobre os pagamentos e só com `Decimal`;
  - os comandos CLI (`create-user`, `seed-demo`) → `flask criar-dono`, `flask seed`;
  - o `gunicorn.conf.py`, o serviço systemd e a `TestConfig` com SQLite em memória.
- **Rationale**: o rhua_bar não registra vendas nem tem caixa, só um faturamento diário digitado. Quase nada do código serve diretamente; o que vale são os padrões. Um pacote em comum acoplaria dois sistemas que só se parecem por fora.
- **Alternatives considered**: pacote Python compartilhado (rejeitado: acoplamento e mudanças no rhua_bar); banco compartilhado (rejeitado: são bares diferentes).

### D2. Validação: Marshmallow 4

- **Decision**: schemas Marshmallow em `app/schemas/`, um por recurso. Dinheiro usa `fields.Decimal(as_string=True, places=2)`.
- **Rationale**: primeira opção do documento do projeto; trata `Decimal` nativamente e integra bem com Flask.
- **Alternatives considered**: Pydantic; o validador caseiro do rhua_bar (`validation.Field`).

### D3. Hash de senha: argon2

- **Decision**: `argon2-cffi` (`PasswordHasher`), com `check_needs_rehash` no login.
- **Alternatives considered**: pbkdf2 do werkzeug, padrão do rhua_bar.

### D4. Formato do JSON

- **Decision**: chaves em snake_case; dinheiro como string decimal com duas casas (`"12.50"`); erros como `{"erro": "mensagem", "codigo": "CODIGO_ESTAVEL"}`.
- **Rationale**: string decimal nunca passa por float, nem no servidor nem no app.
- **Alternatives considered**: camelCase, número e `{"message"}` do rhua_bar.

### D5. Precisão monetária: `Numeric(10, 2)`

- **Decision**: `Numeric(10, 2)` no banco e `Decimal` no Python; arredondamento `ROUND_HALF_UP` só na entrada, recusando mais de duas casas (spec: edge cases).

## Incógnitas técnicas

### R1. Incremento atômico de item (FR-003, FR-004, SC-003)

- **Decision**: toda operação em item começa com `SELECT ... FOR UPDATE` na linha da comanda (`with_for_update()`), confere se ela está aberta e então aplica o padrão do documento:
  1. `UPDATE item_comanda SET quantidade = quantidade + 1 WHERE comanda_id=? AND produto_id=?`;
  2. se `rowcount == 0`, `INSERT` com o preço atual do produto;
  3. se der `IntegrityError` no `UNIQUE(comanda_id, produto_id)`, rollback do savepoint e repetir o `UPDATE`.
  
  O –1 é `UPDATE ... SET quantidade = quantidade - 1 WHERE ... AND quantidade > 0` seguido de `DELETE ... WHERE ... AND quantidade = 0`.
- **Rationale**: o lock da comanda serializa operações na mesma comanda e fecha a corrida entre "lançar" e "fechar" (edge case "comanda que o outro acabou de fechar"). O padrão UPDATE→INSERT→retry continua como segunda barreira e é portável para SQLite (que ignora `FOR UPDATE` mas serializa escritas).
- **Alternatives considered**: só o UPDATE/INSERT sem lock (não resolve a corrida com o fechamento); lock otimista com coluna de versão (gera erro visível para o usuário em toque simultâneo).

### R2. Uma comanda aberta por cliente (FR-002)

- **Decision**: coluna `cliente_aberta_id` na comanda, igual a `cliente_id` enquanto aberta e `NULL` quando fechada, com `UNIQUE`. Uma segunda abertura simultânea cai em `IntegrityError` e a API responde 409 `COMANDA_JA_ABERTA` com o id da comanda existente.
- **Rationale**: MySQL não tem índice parcial; `UNIQUE` aceita vários `NULL` em MySQL e SQLite.
- **Alternatives considered**: coluna gerada (sintaxe diferente nos dois bancos); checagem só na aplicação (perde a corrida).

### R3. Busca de cliente sem acento (FR-020, FR-021, SC-008)

- **Decision**: coluna `nome_busca` (nome em minúsculas e sem acentos, via `unicodedata`), preenchida pelo service a cada gravação e indexada. A busca é `nome_busca LIKE '%termo%'`, com o termo normalizado do mesmo jeito. A coluna `nome` também usa a collation `utf8mb4_0900_ai_ci` no MySQL, como pedido. A ordenação "começa com" usa `CASE WHEN nome_busca LIKE 'termo%'`; a frequência é um `LEFT JOIN` com a contagem de comandas dos últimos 30 dias.
- **Rationale**: o `lower()` do SQLite só trata ASCII (problema conhecido no rhua_bar), então só a collation faria os testes divergirem da produção. Com algumas centenas de clientes, `LIKE '%x%'` sem índice responde em milissegundos.
- **Alternatives considered**: depender só da collation do MySQL (testes em SQLite não refletiriam a regra); FULLTEXT (não acha trechos no meio da palavra).

### R4. Testes de concorrência (SC-003)

- **Decision**: dois níveis:
  - padrão (`pytest`): SQLite **em arquivo** (`tmp_path`), threads disparando incrementos e aberturas simultâneas, mais testes que forçam o `IntegrityError` do passo 3 com monkeypatch;
  - marcador `@pytest.mark.mysql`: os mesmos testes contra MySQL real quando `TEST_DATABASE_URL` está definido (`pytest -m mysql`). É o único ponto que exige MySQL.
- **Rationale**: SQLite em memória tem uma conexão só e não exercita concorrência; o lock de linha só existe de fato no MySQL.

### R5. Sessão, refresh e revogação (FR-028 a FR-032)

- **Decision**:
  - access token de 30 min com `papel` e `ver` (versão de token) nos claims; refresh de 30 dias;
  - `POST /auth/refresh` devolve access **e** refresh novos e revoga o refresh usado (rotação). Na prática, a sessão dura enquanto o celular for usado ao menos uma vez a cada 30 dias;
  - blocklist por `jti` na tabela `token_revogado`, consultada no `token_in_blocklist_loader`; `flask limpar-tokens` remove os já expirados;
  - `usuario.token_version`, incrementado ao desativar ou trocar a senha, conferido no `user_lookup_loader` contra o claim `ver`.
- **Alternatives considered**: refresh fixo de 30 dias (pede login no 31º dia mesmo em uso contínuo).

### R6. Limite de tentativas de login (FR-032)

- **Decision**: Flask-Limiter com dois limites em `/auth/login`: `5/minute` por IP e `5/minute` pelo `usuario` enviado no corpo. Armazenamento em memória, com o gunicorn em **1 worker com 8 threads** (`gthread`), para que o contador seja único. `ProxyFix` para pegar o IP real atrás do Nginx.
- **Rationale**: são dois usuários; um processo com threads atende de sobra e evita Redis no VPS.
- **Alternatives considered**: Redis (mais um serviço para manter); tabela de tentativas no banco (mais código).

### R7. Dia operacional (FR-037, SC-004)

- **Decision**: `DIA_OPERACIONAL_VIRA_AS=06:00` no `.env`. Datas gravadas em UTC; a função pura `dia_operacional(instante_utc) -> date` converte para `America/Sao_Paulo` (`zoneinfo`) e subtrai um dia se a hora local for anterior à virada. O dia é gravado como coluna `dia_operacional` (`Date`, indexada) no fechamento da comanda, no pagamento de fiado e na abertura do caixa.
- **Rationale**: gravar o dia evita recalcular fuso em SQL (que difere entre MySQL e SQLite) e mantém o relatório exato mesmo se a virada mudar depois.

### R8. Reabertura de comanda e estorno (FR-014, edge case de fiado)

- **Decision**: pagamentos da comanda não são apagados na reabertura: ganham `estornado_em` e `estornado_por_id` e saem dos relatórios e do saldo. Se a comanda tinha fiado e o saldo do cliente ficaria negativo sem esse fiado, a reabertura é recusada com `FIADO_JA_PAGO`.
- **Rationale**: mantém a auditoria e permite explicar diferenças no caixa.

### R9. Caixa (FR-047 a FR-051)

- **Decision**: uma linha por dia operacional (`UNIQUE(dia_operacional)`). O esperado é calculado na hora: troco inicial + soma dos pagamentos não estornados com forma do tipo `dinheiro` no dia (comandas e fiado). No fechamento, o esperado é gravado; se depois dele entrar dinheiro no mesmo dia, a resposta do caixa traz `esperado_atual` diferente de `esperado_no_fechamento` e `desatualizado: true`.
- **Alternatives considered**: travar pagamentos em dinheiro com caixa fechado (rejeitado na clarificação: o caixa não trava a operação).

### R10. Formas de pagamento especiais (FR-044 a FR-046)

- **Decision**: coluna `tipo` (`dinheiro`, `fiado`, `outro`) com `UNIQUE` em `tipo_especial` (preenchida só para dinheiro e fiado). As regras de troco, conferência de caixa e saldo devedor usam o `tipo`, nunca o nome, então o dono pode renomear à vontade.

### R11. App mobile: NativeScript-Vue 3

- **Decision**: NativeScript 9 (`nativescript` CLI 9.1, `@nativescript/core` 9.1) com `nativescript-vue` 3.1, TypeScript e Pinia. Token no `@nativescript/secure-storage` (Android Keystore). HTTP com o `fetch` do runtime, isolado em `src/api/` para facilitar a fila offline da v2. Regras sem dependência de UI (cliente HTTP, renovação de token, formatação de dinheiro com string decimal, debounce) ficam em TS puro e são testadas com Vitest.
- **Rationale**: stack definida no documento do projeto; a lógica fora das telas permite testar sem emulador.
- **Alternatives considered**: testes de UI com o runner do NativeScript (lentos e frágeis para o ganho aqui; fica para depois se precisar).

### R12. Deploy

- **Decision**: no mesmo VPS do rhua_bar: Nginx → gunicorn em `127.0.0.1:8020` (o rhua_bar usa 8010), serviço systemd `baependi-api`, Let's Encrypt via certbot para `baependi.edasolutions.com.br`, banco `baependi` separado no MySQL 8 local e `mysqldump` diário com retenção de 14 dias via cron. APK de release assinado com keystore guardada fora do repositório, instalado direto nos dois celulares.
