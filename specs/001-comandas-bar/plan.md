# Implementation Plan: App de Comandas — Bar Baependi

**Branch**: `001-comandas-bar` | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-comandas-bar/spec.md`

## Summary

Substituir a folha de papel e o caderno do Bar Baependi por um app Android em que dono e atendente abrem comandas por nome do cliente, lançam consumo com um toque por unidade, fecham com uma ou mais formas de pagamento, controlam o fiado, abrem e fecham o caixa e veem o resumo do dia.

Abordagem: uma API Flask (Python 3.12, SQLAlchemy 2, MySQL 8) com as regras de negócio em services sem Flask, e um app NativeScript-Vue 3 que só exibe o que a API calcula. A parte financeira do rhua_bar é reaproveitada copiando e adaptando os seus padrões (cadastro de formas de pagamento, permissões por decorator, callbacks de JWT, relatório agregado no servidor, comandos CLI), sem pacote compartilhado. Caixa e pagamento por comanda são novos, porque o rhua_bar não os tem. Decisões e alternativas em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.12 (backend); TypeScript 5 sobre NativeScript 9 (mobile)

**Primary Dependencies**: Flask 3.1, Flask-SQLAlchemy 3.1 / SQLAlchemy 2.1 (`Mapped[]`/`mapped_column`), Flask-Migrate 4 (Alembic), Flask-JWT-Extended 4.7, Marshmallow 4, argon2-cffi 25, Flask-Limiter 4, PyMySQL 1.2, gunicorn; mobile: nativescript-vue 3.1, @nativescript/core 9.1, Pinia, @nativescript/secure-storage 4

**Storage**: MySQL 8 (banco `baependi`, utf8mb4, collation `utf8mb4_0900_ai_ci` em `cliente.nome`); SQLite em memória nos testes e SQLite em arquivo nos testes de concorrência

**Testing**: pytest (backend, com marcador `mysql` para concorrência em MySQL real); Vitest (camadas `src/api` e `src/domain` do app); ruff (lint e format); ESLint no app

**Target Platform**: VPS Linux (Hostinger, Ubuntu 24.04) com Nginx + systemd + Let's Encrypt; celulares Android, APK instalado sem loja

**Project Type**: mobile + API

**Performance Goals**: busca de cliente < 1 s após parar de digitar (SC-008); lançamento de item com resposta da API < 300 ms p95 no VPS; 100% dos toques concorrentes contabilizados (SC-003)

**Constraints**: dinheiro só em `Decimal`/`Numeric(10,2)` e string decimal no JSON; datas em UTC no banco e `America/Sao_Paulo` na tela; regras e permissões no servidor; sem fila offline na v1, mas camada de API isolada no app; nenhum segredo no código

**Scale/Scope**: 1 bar, 2 usuários simultâneos, algumas centenas de clientes, ~100 produtos, dezenas de comandas por noite; ~30 rotas de API e ~12 telas

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

A constituição (`.specify/memory/constitution.md`) ainda é o modelo sem preencher, então não há princípios ratificados. Até ela existir, os gates abaixo usam as regras de trabalho do documento do projeto e da spec.

| Gate | Situação |
|---|---|
| Regras de negócio em `services/`, testáveis sem HTTP; rotas só validam, chamam o service e serializam | PASS: estrutura abaixo |
| Permissões no servidor; teste de 403 para cada rota do dono com token de atendente | PASS: `@requer_papel` + teste parametrizado sobre a lista de rotas `D` do contrato |
| Dinheiro nunca em float | PASS: D4, D5 |
| Todas as mudanças de schema por migration revisada; `flask db upgrade` funciona do zero | PASS: verificado ao fim de cada fase |
| Configuração por `.env`, sem segredo no código; primeiro dono por CLI | PASS: R5, `flask criar-dono` |
| Conflitos com o rhua_bar decididos pelo usuário | PASS: D1 a D5, decididos em 2026-12-01 |
| ruff limpo; testes verdes ao fim de cada fase; commits pequenos | PASS: critério de saída de cada fase |

**Re-check pós-design**: PASS. O design não adicionou serviços (Redis evitado em R6) nem camadas além das pedidas. Recomenda-se rodar `/speckit-constitution` para transformar a tabela acima em constituição.

## Project Structure

### Documentation (this feature)

```text
specs/001-comandas-bar/
├── plan.md              # Este arquivo
├── research.md          # Fase 0: decisões técnicas
├── data-model.md        # Fase 1: tabelas, regras e estados
├── quickstart.md        # Fase 1: como validar de ponta a ponta
├── contracts/
│   └── api.md           # Fase 1: contrato REST
├── checklists/
│   └── requirements.md
└── tasks.md             # Gerado por /speckit-tasks
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── __init__.py          # create_app, callbacks JWT, handlers de erro {"erro","codigo"}
│   ├── config.py            # Config / TestConfig, lê .env
│   ├── extensions.py        # db, migrate, jwt, limiter
│   ├── erros.py             # ErroNegocio(codigo, mensagem, http, **extras)
│   ├── permissoes.py        # PAPEIS, @requer_papel (adaptado do rhua_bar)
│   ├── tempo.py             # agora_utc(), dia_operacional()
│   ├── texto.py             # normalizar_nome(), normalizar_telefone()
│   ├── cli.py               # criar-dono, seed, limpar-tokens
│   ├── models/              # usuario, cliente, produto, comanda, financeiro (forma, pagamentos, caixa)
│   ├── schemas/             # Marshmallow, um por recurso
│   ├── services/            # regras: auth, clientes, produtos, comandas, fiado, caixa, relatorios
│   ├── financeiro/          # vindo do rhua_bar: formas de pagamento (cadastro), agregação de relatório
│   └── api/                 # blueprints: auth, usuarios, clientes, produtos, formas_pagamento,
│                            #             comandas, fiado, caixa, relatorios
├── migrations/
├── tests/
│   ├── conftest.py          # app, client, login(papel), fábricas
│   ├── unit/                # services e funções puras (tempo, texto, dinheiro)
│   ├── api/                 # rotas, contratos e 403
│   └── concorrencia/        # SQLite em arquivo + marcador mysql
├── wsgi.py
├── gunicorn.conf.py         # 1 worker gthread, 8 threads, 127.0.0.1:8020
├── pyproject.toml           # ruff e pytest
├── requirements.txt / requirements-dev.txt
└── .env.example

mobile/
├── src/
│   ├── api/                 # cliente HTTP, renovação de token, erros tipados (TS puro)
│   ├── domain/              # dinheiro (string decimal), debounce, formatação de datas (TS puro)
│   ├── stores/              # Pinia: auth, comandas, cadastros
│   ├── views/               # Login, Comandas, NovaComanda, Comanda, AdicionarProduto, Fechar,
│   │                        # Caixa, e do dono: Clientes, Produtos, FormasPagamento, Usuarios,
│   │                        # Fiados, FiadoCliente, ResumoDia, Configuracoes
│   ├── components/
│   └── app.ts
├── tests/                   # Vitest para src/api e src/domain
├── App_Resources/Android/
├── nativescript.config.ts
└── package.json

deploy/
├── nginx-baependi.conf
├── baependi-api.service
├── backup-mysql.sh          # mysqldump diário, retenção de 14 dias
└── DEPLOY.md
```

**Structure Decision**: mobile + API em um só repositório (`backend/`, `mobile/`, `deploy/`), seguindo a estrutura sugerida no documento do projeto. `financeiro/` guarda o que veio adaptado do rhua_bar; caixa e pagamentos ficam em `services/` porque são regras novas do Baependi.

## Fases de implementação

Uma fase por vez; cada uma termina com testes verdes, `ruff` limpo, `flask db upgrade` funcionando do zero, commits pequenos e um resumo curto para aprovação.

| Fase | Entrega | Histórias / requisitos |
|---|---|---|
| 1 | ✅ Análise do rhua_bar e decisões de reaproveitamento (D1 a D5) | FR-039 |
| 2 | Base do backend: estrutura, config, erros, modelos de usuário e token, primeira migration, `criar-dono`, login/refresh/logout, `token_version`, limite de tentativas, papéis | US3, FR-028 a FR-036 |
| 3 | Clientes (busca), produtos (mais vendidos), comandas e itens com concorrência; seed | US1, US6, FR-001 a FR-010, FR-019 a FR-027 |
| 4 | Formas de pagamento, fechamento com divisão e troco, reabertura com estorno, fiado, caixa | US2, US4, FR-011 a FR-018, FR-044 a FR-051 |
| 5 | Resumo do dia e histórico de caixa | US5, FR-037, FR-038, SC-004 |
| 6 | App: configuração, login, comandas, nova comanda, adicionar, desfazer, fechar, caixa | US1 a US3 no app, FR-043 |
| 7 | App: telas do dono (clientes, produtos, formas, usuários, fiados, resumo) | US4 a US6 no app |
| 8 | Deploy: gunicorn + systemd, Nginx, HTTPS, backup diário, `DEPLOY.md` | — |
| 9 | APK de release assinado e instruções de instalação nos dois celulares | — |

## Complexity Tracking

Nenhuma violação a justificar.
