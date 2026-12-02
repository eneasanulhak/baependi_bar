# Data Model: App de Comandas — Bar Baependi

**Feature**: `001-comandas-bar` | **Date**: 2026-12-01 | **Plan**: [plan.md](plan.md)

Convenções para todas as tabelas:

- `id` inteiro autoincremental; `criado_em` e `atualizado_em` em UTC (`DateTime`), preenchidos pelo SQLAlchemy.
- Dinheiro é `Numeric(10, 2)` / `Decimal`, sempre ≥ 0 salvo indicação.
- Nada com histórico é apagado: o campo `ativo` faz o papel de exclusão.
- `dia_operacional` é `Date`, calculado no servidor a partir do instante UTC (ver [research.md](research.md) R7).

## Diagrama de relações

```text
usuario 1─* comanda (aberta_por, fechada_por, reaberta_por)
usuario 1─* evento_item, pagamento_comanda, pagamento_fiado, caixa
cliente 1─* comanda 1─* item_comanda *─1 produto
                    1─* evento_item
                    1─* pagamento_comanda *─1 forma_pagamento
cliente 1─* pagamento_fiado *─1 forma_pagamento
usuario 1─* token_revogado
caixa (1 por dia_operacional)
```

## usuario

| Campo | Tipo | Regras |
|---|---|---|
| nome | String(80) | obrigatório |
| usuario | String(40) | login; único; minúsculas, sem espaços |
| senha_hash | String(255) | argon2; nunca serializado |
| papel | Enum(`dono`, `atendente`) | obrigatório |
| ativo | Boolean | padrão true |
| token_version | Integer | padrão 0; +1 ao desativar ou trocar a senha (FR-031) |

Regra: não é possível desativar ou rebaixar o último dono ativo (`ULTIMO_DONO`).

## token_revogado

| Campo | Tipo | Regras |
|---|---|---|
| jti | String(36) | único, indexado |
| usuario_id | FK usuario | |
| tipo | Enum(`access`, `refresh`) | |
| expira_em | DateTime | usado por `flask limpar-tokens` |

## cliente

| Campo | Tipo | Regras |
|---|---|---|
| nome | String(120) | obrigatório, sem espaços nas pontas; collation `utf8mb4_0900_ai_ci` no MySQL; não é único |
| nome_busca | String(120) | minúsculo e sem acento, derivado de `nome`; indexado |
| telefone | String(15), nulo | só dígitos (10 ou 11); único quando informado |
| ativo | Boolean | inativo some da busca (FR-020), continua no histórico e no fiado |
| criado_por_id | FK usuario | |

Saldo de fiado (derivado, não armazenado): soma dos `pagamento_comanda` não estornados com forma do tipo `fiado` das comandas do cliente, menos a soma dos `pagamento_fiado` do cliente.

## produto

| Campo | Tipo | Regras |
|---|---|---|
| nome | String(80) | obrigatório; único sem diferenciar maiúsculas e acentos (via `nome_busca`) |
| nome_busca | String(80) | derivado; único |
| preco | Numeric(10,2) | > 0 |
| categoria | String(40) | texto livre; o app sugere as categorias já usadas |
| ativo | Boolean | inativo não aparece para adicionar (FR-026) |

## forma_pagamento

| Campo | Tipo | Regras |
|---|---|---|
| nome | String(40) | único sem diferenciar maiúsculas e acentos |
| tipo | Enum(`dinheiro`, `fiado`, `outro`) | define o comportamento (R10) |
| tipo_especial | String(10), nulo | = `tipo` quando for dinheiro ou fiado; `UNIQUE` (garante um de cada) |
| ordem | Integer | ordem de exibição |
| ativo | Boolean | dinheiro e fiado não podem ser desativados (`FORMA_ESPECIAL`) |

Carga inicial (migration de dados): Dinheiro (dinheiro), Pix, Cartão de débito, Cartão de crédito (outro), Fiado (fiado).

## comanda

| Campo | Tipo | Regras |
|---|---|---|
| cliente_id | FK cliente | obrigatório |
| status | Enum(`aberta`, `fechada`) | |
| cliente_aberta_id | FK cliente, nulo | = `cliente_id` quando aberta, `NULL` quando fechada; `UNIQUE` (R2) |
| aberta_por_id, aberta_em | FK usuario, DateTime | |
| fechada_por_id, fechada_em | nulos | preenchidos no fechamento |
| dia_operacional | Date, nulo, indexado | do último fechamento |
| reaberta_por_id, reaberta_em | nulos | última reabertura (FR-014) |

Valores derivados na resposta: `subtotal` de cada item = `quantidade × preco_unitario`; `total` = soma dos subtotais.

### Estados

```text
           abrir                fechar (pagamentos = total, ≥1 item)
 (nada) ─────────► aberta ───────────────────────────► fechada
                     ▲                                    │
                     └──────── reabrir (só dono) ─────────┘
                        estorna pagamentos; recusa se fiado já pago (FIADO_JA_PAGO)
```

- Itens só mudam em `aberta` (`COMANDA_FECHADA`).
- Fechar exige ao menos um item (`COMANDA_VAZIA`) e soma dos pagamentos = total (`PAGAMENTO_DIFERENTE_DO_TOTAL`, com o valor que falta ou sobra).

## item_comanda

| Campo | Tipo | Regras |
|---|---|---|
| comanda_id | FK comanda | |
| produto_id | FK produto | |
| quantidade | Integer | ≥ 1; a linha é apagada ao chegar a 0 (FR-005) |
| preco_unitario | Numeric(10,2) | copiado do produto no INSERT (FR-006) |

`UNIQUE(comanda_id, produto_id)`. Operações atômicas descritas em [research.md](research.md) R1. Produto inativo já presente pode ser incrementado; inativo ausente é recusado (`PRODUTO_INATIVO`).

## evento_item

| Campo | Tipo | Regras |
|---|---|---|
| comanda_id | FK comanda | indexado |
| produto_id | FK produto | |
| delta | SmallInteger | +1 ou –1 |
| desfazer | Boolean | true quando o –1 veio do botão "Desfazer" (FR-009) |
| usuario_id | FK usuario | quem tocou (FR-008) |

Só inserção; nunca atualizado. Não tem `atualizado_em`.

## pagamento_comanda

| Campo | Tipo | Regras |
|---|---|---|
| comanda_id | FK comanda | |
| forma_pagamento_id | FK forma_pagamento | ativa no momento do fechamento |
| valor | Numeric(10,2) | > 0; valor aplicado à comanda |
| valor_entregue | Numeric(10,2), nulo | só para dinheiro; troco = entregue − valor (edge case "nota maior") |
| dia_operacional | Date, indexado | do fechamento |
| registrado_por_id | FK usuario | |
| estornado_em, estornado_por_id | nulos | preenchidos na reabertura (R8) |

Regras: no máximo um troco por fechamento (só a parte em dinheiro aceita `valor_entregue > valor`).

## pagamento_fiado

| Campo | Tipo | Regras |
|---|---|---|
| cliente_id | FK cliente | |
| forma_pagamento_id | FK forma_pagamento | não pode ser do tipo `fiado` (`FORMA_INVALIDA`) |
| valor | Numeric(10,2) | > 0 e ≤ saldo atual (`VALOR_ACIMA_DO_SALDO`) |
| valor_entregue | Numeric(10,2), nulo | só dinheiro |
| dia_operacional | Date, indexado | do recebimento (FR-018) |
| registrado_por_id | FK usuario | |

Concorrência: o service trava a linha do cliente (`with_for_update()`) antes de conferir o saldo.

## caixa

| Campo | Tipo | Regras |
|---|---|---|
| dia_operacional | Date | `UNIQUE` (FR-047) |
| status | Enum(`aberto`, `fechado`) | |
| troco_inicial | Numeric(10,2) | ≥ 0 |
| aberto_por_id, aberto_em | | |
| valor_contado | Numeric(10,2), nulo | ≥ 0; no fechamento |
| esperado_no_fechamento | Numeric(10,2), nulo | gravado no fechamento |
| diferenca | Numeric(10,2), nulo | contado − esperado (pode ser negativa) |
| observacao | String(255), nulo | |
| fechado_por_id, fechado_em | nulos | |
| reaberto_por_id, reaberto_em | nulos | só dono (FR-051) |

### Estados

```text
 (nada) ──abrir(troco)──► aberto ──fechar(contado)──► fechado
                            ▲                            │
                            └──── reabrir (só dono) ─────┘
```

Derivado: `esperado_atual` = troco inicial + pagamentos em dinheiro não estornados do dia (comandas e fiado); `desatualizado` = fechado e `esperado_atual ≠ esperado_no_fechamento`. Um dia anterior com caixa `aberto` é mostrado ao dono como "não conferido".

## Mapeamento requisito → entidade

| Requisito | Onde |
|---|---|
| FR-002 | `comanda.cliente_aberta_id` UNIQUE |
| FR-003/004 | `item_comanda` UNIQUE + R1 |
| FR-006 | `item_comanda.preco_unitario` |
| FR-008 | `evento_item` |
| FR-014 | `comanda.reaberta_*`, `pagamento_comanda.estornado_*` |
| FR-015 a FR-018 | saldo derivado, `pagamento_fiado` |
| FR-023 | `cliente.telefone` UNIQUE |
| FR-031 | `usuario.token_version`, `token_revogado` |
| FR-044 a FR-046 | `forma_pagamento` |
| FR-047 a FR-051 | `caixa` |
