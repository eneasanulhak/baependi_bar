# Contrato da API REST — Bar Baependi

**Feature**: `001-comandas-bar` | **Date**: 2026-12-01 | **Plan**: [../plan.md](../plan.md)

Base: `https://baependi.edasolutions.com.br/api`. JSON em UTF-8, chaves em snake_case.

## Convenções

- **Autenticação**: `Authorization: Bearer <access_token>` em tudo, exceto `POST /auth/login` e `GET /health`. `POST /auth/refresh` usa o refresh token no mesmo cabeçalho.
- **Dinheiro**: string decimal com duas casas (`"12.50"`). Entrada com mais de duas casas, negativa ou zero (onde não permitido) → 422 `VALOR_INVALIDO`.
- **Datas**: instantes em ISO 8601 UTC (`2026-12-01T23:10:00Z`); o app exibe em `America/Sao_Paulo`. Dias operacionais como `AAAA-MM-DD`.
- **Erro**: sempre `{"erro": "mensagem em português", "codigo": "CODIGO"}`, com campos extras quando úteis (ex.: `comanda_id`, `falta`, `campos`).
- **Papéis**: `T` = todos os logados (atendente e dono); `D` = só dono. Atendente em rota `D` → 403 `SEM_PERMISSAO` (FR-035).

### Códigos de erro

| HTTP | codigo | Quando |
|---|---|---|
| 401 | `NAO_AUTENTICADO` | sem token, token inválido ou revogado |
| 401 | `TOKEN_EXPIRADO` | access expirado: o app chama `/auth/refresh` e repete a requisição |
| 401 | `CREDENCIAIS_INVALIDAS` | login errado (mesma mensagem para usuário inexistente ou senha errada) |
| 401 | `USUARIO_INATIVO` | usuário desativado ou `token_version` mudou |
| 403 | `SEM_PERMISSAO` | papel sem acesso |
| 404 | `NAO_ENCONTRADO` | recurso inexistente |
| 409 | `COMANDA_JA_ABERTA` | cliente já tem comanda aberta (traz `comanda_id`) |
| 409 | `COMANDA_FECHADA` | alterar itens ou fechar comanda já fechada |
| 409 | `COMANDA_ABERTA` | reabrir comanda que não está fechada |
| 409 | `FIADO_JA_PAGO` | reabrir comanda cujo fiado já foi abatido além do possível |
| 409 | `TELEFONE_DUPLICADO` | telefone já usado por outro cliente |
| 409 | `NOME_DUPLICADO` | produto, forma de pagamento ou login repetido |
| 409 | `CAIXA_JA_ABERTO` | já existe caixa no dia operacional (traz `caixa_id`) |
| 409 | `CAIXA_FECHADO` / `CAIXA_NAO_FECHADO` | transição de caixa inválida |
| 409 | `FORMA_ESPECIAL` | desativar dinheiro ou fiado |
| 409 | `ULTIMO_DONO` | desativar ou rebaixar o último dono ativo |
| 422 | `DADOS_INVALIDOS` | validação de schema (traz `campos: {nome: [mensagens]}`) |
| 422 | `VALOR_INVALIDO` | dinheiro fora das regras |
| 422 | `COMANDA_VAZIA` | fechar sem itens |
| 422 | `PAGAMENTO_DIFERENTE_DO_TOTAL` | soma ≠ total (traz `total`, `soma`, `falta` ou `sobra`) |
| 422 | `PRODUTO_INATIVO` / `FORMA_INATIVA` / `CLIENTE_INATIVO` | uso de cadastro inativo |
| 422 | `FORMA_INVALIDA` | fiado usado para pagar fiado, ou troco fora do dinheiro |
| 422 | `VALOR_ACIMA_DO_SALDO` | pagamento de fiado maior que o saldo (traz `saldo`) |
| 429 | `MUITAS_TENTATIVAS` | limite de login (FR-032) |

## Saúde e autenticação

| Método | Rota | Papel | Corpo → Resposta |
|---|---|---|---|
| GET | `/health` | público | → `{"status": "ok"}` |
| POST | `/auth/login` | público | `{usuario, senha}` → `{access_token, refresh_token, usuario: Usuario}` |
| POST | `/auth/refresh` | refresh | → `{access_token, refresh_token}`; revoga o refresh usado |
| POST | `/auth/logout` | T | `{refresh_token?}` → 204; revoga o access e, se enviado, o refresh |
| GET | `/auth/me` | T | → `Usuario` |

`Usuario` = `{id, nome, usuario, papel, ativo}`.

## Usuários (D)

| Método | Rota | Corpo → Resposta |
|---|---|---|
| GET | `/usuarios` | → `[Usuario]` |
| POST | `/usuarios` | `{nome, usuario, senha, papel}` → 201 `Usuario` |
| PATCH | `/usuarios/<id>` | `{nome?, papel?, ativo?, senha?}` → `Usuario`; `ativo=false` ou `senha` invalidam as sessões dele |

Senha: mínimo 8 caracteres.

## Clientes

| Método | Rota | Papel | Corpo → Resposta |
|---|---|---|---|
| GET | `/clientes/busca?q=jo` | T | → `[ClienteBusca]`, máx. 15; `q` com menos de 2 caracteres → `[]` |
| POST | `/clientes` | T | `{nome, telefone?}` → 201 `Cliente` |
| GET | `/clientes?q=&ativo=&pagina=` | D | → `{itens: [Cliente], pagina, total}` (50 por página) |
| PATCH | `/clientes/<id>` | D | `{nome?, telefone?, ativo?}` → `Cliente` |

`Cliente` = `{id, nome, telefone, ativo, criado_em, atualizado_em}`.
`ClienteBusca` = `{id, nome, telefone, comanda_aberta_id}` (`comanda_aberta_id` nulo se não houver). Ordem: começa com o termo, depois nº de comandas nos últimos 30 dias, depois nome.

## Produtos

| Método | Rota | Papel | Corpo → Resposta |
|---|---|---|---|
| GET | `/produtos?q=&ativos=1` | T | → `[Produto]` (`ativos=0` só para o dono) |
| GET | `/produtos/mais-vendidos?limite=12` | T | → `[Produto]` ativos, por quantidade vendida nos últimos 30 dias |
| GET | `/produtos/categorias` | D | → `["Cerveja", ...]` |
| POST | `/produtos` | D | `{nome, preco, categoria}` → 201 `Produto` |
| PATCH | `/produtos/<id>` | D | `{nome?, preco?, categoria?, ativo?}` → `Produto` |

`Produto` = `{id, nome, preco, categoria, ativo}`. Não há DELETE (FR-026).

## Formas de pagamento

| Método | Rota | Papel | Corpo → Resposta |
|---|---|---|---|
| GET | `/formas-pagamento?ativas=1` | T | → `[Forma]` em `ordem` |
| POST | `/formas-pagamento` | D | `{nome, ordem?}` → 201 `Forma` (sempre `tipo = outro`) |
| PATCH | `/formas-pagamento/<id>` | D | `{nome?, ordem?, ativo?}` → `Forma` |

`Forma` = `{id, nome, tipo, ordem, ativo}`.

## Comandas (T, salvo indicação)

| Método | Rota | Corpo → Resposta |
|---|---|---|
| GET | `/comandas?status=aberta` | → `[ComandaResumo]` por `aberta_em` |
| POST | `/comandas` | `{cliente_id}` ou `{cliente_nome, cliente_telefone?}` → 201 `Comanda`; 409 `COMANDA_JA_ABERTA` |
| GET | `/comandas/<id>` | → `Comanda` |
| POST | `/comandas/<id>/itens` | `{produto_id}` → `Comanda` (+1) |
| PATCH | `/comandas/<id>/itens/<produto_id>` | `{delta: 1 \| -1, desfazer?: bool}` → `Comanda` |
| POST | `/comandas/<id>/fechar` | `{pagamentos: [{forma_pagamento_id, valor, valor_entregue?}]}` → `Comanda` com `troco` |
| POST | `/comandas/<id>/reabrir` | D → `Comanda` |
| GET | `/comandas?status=fechada&dia=AAAA-MM-DD` | D → `[ComandaResumo]` |

`ComandaResumo` = `{id, cliente: {id, nome}, status, total, aberta_em}`.

`Comanda`:

```json
{
  "id": 42, "status": "aberta",
  "cliente": {"id": 7, "nome": "José", "telefone": "35999990000"},
  "itens": [
    {"produto_id": 3, "nome": "Brahma 600", "quantidade": 4,
     "preco_unitario": "12.00", "subtotal": "48.00"}
  ],
  "total": "48.00",
  "pagamentos": [], "troco": null,
  "aberta_por": "ana", "aberta_em": "2026-12-01T22:01:00Z",
  "fechada_por": null, "fechada_em": null,
  "reaberta_por": null, "reaberta_em": null,
  "dia_operacional": null
}
```

Cada item de `pagamentos` = `{forma_pagamento_id, forma, tipo, valor, valor_entregue}`; estornados não aparecem.

## Fiado (D)

| Método | Rota | Corpo → Resposta |
|---|---|---|
| GET | `/fiado` | → `[{cliente: {id, nome, telefone}, saldo}]` com saldo > 0, maior primeiro |
| GET | `/clientes/<id>/fiado` | → `{cliente, saldo, comandas: [{id, fechada_em, valor_fiado}], pagamentos: [PagamentoFiado]}` |
| POST | `/fiado/<cliente_id>/pagamentos` | `{forma_pagamento_id, valor, valor_entregue?}` → 201 `{pagamento: PagamentoFiado, saldo, troco}` |

`PagamentoFiado` = `{id, forma, valor, dia_operacional, registrado_por, criado_em}`.

## Caixa

| Método | Rota | Papel | Corpo → Resposta |
|---|---|---|---|
| GET | `/caixa/atual` | T | → `Caixa` do dia operacional corrente, ou `null` (o app mostra o aviso de FR-050) |
| POST | `/caixa/abrir` | T | `{troco_inicial}` → 201 `Caixa`; 409 `CAIXA_JA_ABERTO` |
| POST | `/caixa/<id>/fechar` | T | `{valor_contado, observacao?}` → `Caixa` |
| POST | `/caixa/<id>/reabrir` | D | → `Caixa` |
| GET | `/caixa?de=&ate=` | D | → `[Caixa]` (histórico com sobra/falta) |

`Caixa` = `{id, dia_operacional, status, troco_inicial, esperado_atual, valor_contado, esperado_no_fechamento, diferenca, desatualizado, observacao, aberto_por, aberto_em, fechado_por, fechado_em, reaberto_por, reaberto_em}`.

Para o atendente, `GET /caixa/atual` e a resposta de `fechar` omitem `esperado_atual`, `esperado_no_fechamento` e `diferenca` de dias anteriores; no fechamento do próprio dia, a sobra/falta aparece para quem fechou (FR-048).

## Relatório do dia (D)

`GET /relatorios/dia?data=AAAA-MM-DD` (padrão: dia operacional corrente) →

```json
{
  "dia_operacional": "2026-12-01",
  "total_vendido": "1520.00",
  "por_forma": [{"forma_pagamento_id": 1, "forma": "Dinheiro", "tipo": "dinheiro", "valor": "430.00"}],
  "fiado_lancado": "120.00",
  "fiado_recebido": [{"forma": "Pix", "valor": "60.00"}],
  "fiado_recebido_total": "60.00",
  "produtos": [{"produto_id": 3, "nome": "Brahma 600", "quantidade": 58, "valor": "696.00"}],
  "comandas_abertas": [{"id": 51, "cliente": "José", "total": "36.00"}],
  "caixa": null
}
```

- `total_vendido` = soma dos totais das comandas fechadas no dia (inclui a parte em fiado).
- `por_forma` = pagamentos de comandas no dia, por forma (o fiado aparece como uma das formas).
- `comandas_abertas` = todas as abertas no momento, de qualquer dia.
- SC-004: `total_vendido` = soma de `por_forma`; o caixa usa `por_forma[dinheiro]` + fiado recebido em dinheiro.
