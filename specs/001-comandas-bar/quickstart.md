# Quickstart: validar o App de Comandas — Bar Baependi

**Feature**: `001-comandas-bar` | **Date**: 2026-12-01 | **Plan**: [plan.md](plan.md)

Guia para provar, de ponta a ponta, que a feature funciona. Rotas e payloads em [contracts/api.md](contracts/api.md); tabelas e regras em [data-model.md](data-model.md).

## Pré-requisitos

- Python 3.12, MySQL 8 (só para produção e para `pytest -m mysql`)
- Node.js 24, NativeScript CLI 9 (`npm i -g nativescript`), Android SDK + JDK 17 e um celular Android com depuração USB (ou emulador)
- `curl` e `jq` para os cenários da API

## 1. Backend

```bash
cd backend
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp .env.example .env        # DATABASE_URL, JWT_SECRET_KEY, DIA_OPERACIONAL_VIRA_AS=06:00
.venv/bin/flask db upgrade  # do zero, num banco vazio
.venv/bin/flask criar-dono  # pede nome, usuário e senha
.venv/bin/flask seed        # produtos e um atendente de exemplo (opcional)
.venv/bin/flask run         # :5000
```

Esperado: `curl -s localhost:5000/api/health` → `{"status": "ok"}`.

## 2. Verificações automáticas

```bash
cd backend
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/pytest                                  # SQLite (memória + arquivo para concorrência)
TEST_DATABASE_URL=mysql+pymysql://.../baependi_test .venv/bin/pytest -m mysql   # concorrência no MySQL
```

```bash
cd mobile
npm ci && npm run lint && npm run test   # Vitest na camada src/api e src/domain
```

Esperado: tudo verde. A suíte cobre os itens exigidos pelo projeto: incremento concorrente, preço gravado no item, uma comanda aberta por cliente, pagamento dividido, fiado e pagamento parcial, caixa com sobra/falta, 403 de cada rota do dono com token de atendente, e resumo do dia com virada de meia-noite.

## 3. Cenários manuais pela API

Defina `API=http://localhost:5000/api` e faça login como dono e como atendente (`TD` e `TA` = access tokens).

| # | Cenário | Passos | Resultado esperado | Ref. |
|---|---|---|---|---|
| 1 | Abrir e lançar | `POST /comandas {cliente_nome:"José"}`; 3× `POST /comandas/<id>/itens {produto_id}` | uma linha com `quantidade` 3, `subtotal` e `total` calculados | US1, FR-003 |
| 2 | Uma comanda por cliente | repetir `POST /comandas {cliente_id}` do José | 409 `COMANDA_JA_ABERTA` com `comanda_id` | FR-002 |
| 3 | Preço fixado | dono muda o preço do produto; abrir a comanda | `preco_unitario` antigo mantido | FR-006 |
| 4 | Toques simultâneos | `seq 20 \| xargs -P10 -I{} curl -s -X POST .../itens ...` | quantidade sobe exatamente 20 | FR-004, SC-003 |
| 5 | Pagamento dividido | fechar R$ 50,00 com Pix 30 + Dinheiro 20 | `status: fechada`, dois pagamentos; novo item → 409 `COMANDA_FECHADA` | US2 |
| 6 | Pagamento incompleto | fechar com soma 45 | 422 `PAGAMENTO_DIFERENTE_DO_TOTAL`, `falta: "5.00"` | US2 |
| 7 | Troco | fechar R$ 37,00 com Dinheiro `valor 37, valor_entregue 50` | `troco: "13.00"` | edge case |
| 8 | Permissão | com `TA`: `POST /comandas/<id>/reabrir`, `GET /fiado`, `POST /produtos` | 403 `SEM_PERMISSAO` | FR-035, SC-007 |
| 9 | Fiado parcial | fechar comanda de 80 em Fiado; `POST /fiado/<cliente>/pagamentos` 30 em Pix | saldo 50; pagamento de 60 → 422 `VALOR_ACIMA_DO_SALDO` | US4 |
| 10 | Formas editáveis | dono cria "Voucher"; fecha comanda com ela; desativa | some de `?ativas=1`, continua no pagamento antigo; desativar Dinheiro → 409 `FORMA_ESPECIAL` | FR-044 a FR-046 |
| 11 | Caixa | `POST /caixa/abrir {troco_inicial:"100.00"}`; receber 80 em dinheiro; fechar com `valor_contado:"185.00"` | `esperado_no_fechamento "180.00"`, `diferenca "5.00"` | FR-047, FR-048 |
| 12 | Caixa não trava | sem caixa aberto, fechar uma comanda | fecha normalmente; `GET /caixa/atual` → `null` | FR-050 |
| 13 | Virada do dia | com o relógio do teste em 01:00, fechar comanda | `dia_operacional` = dia anterior; aparece no `/relatorios/dia` dele | FR-037 |
| 14 | Logout | `POST /auth/logout`; repetir qualquer chamada com o mesmo token | 401 `NAO_AUTENTICADO` | FR-031 |
| 15 | Força bruta | 6 logins errados em 1 minuto | 6º → 429 `MUITAS_TENTATIVAS` | FR-032 |

## 4. App no celular

```bash
cd mobile
ns run android            # celular conectado por USB
```

1. Na primeira abertura, configure o endereço do servidor e faça login como atendente. O menu do dono não aparece.
2. Crie uma comanda digitando 2 letras de um cliente frequente; ele aparece no topo da lista (meta: menos de 10 s, SC-002).
3. Na comanda, toque "Adicionar" e um produto da grade de mais vendidos (meta: 3 toques, SC-001). Toque "Desfazer" no aviso: a quantidade volta.
4. Em outro celular, logado como dono, lance um item na mesma comanda; no primeiro, puxe para atualizar e confira o total.
5. Desligue o Wi-Fi/dados e toque um produto: aparece a mensagem de sem conexão e nada muda (FR-043).
6. Como dono: abra o caixa, feche comandas, feche o caixa e confira o Resumo do dia e a tela de Fiados.

## 5. Produção

Seguir `deploy/DEPLOY.md`. Validação final:

- `curl -s https://baependi.edasolutions.com.br/api/health` → `{"status": "ok"}` com certificado válido;
- `systemctl status baependi-api` ativo; `journalctl -u baependi-api` sem erros;
- o backup do dia existe em `/var/backups/baependi/` e restaura num banco vazio;
- o APK de release instalado nos dois celulares aponta para o domínio de produção.
