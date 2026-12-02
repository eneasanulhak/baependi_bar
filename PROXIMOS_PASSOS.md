# Próximos passos — baependi_bar

Situação em 02/12/2026:

- Setup, Fundacional e US1 concluídas (T001–T050). Testes: backend 133 ok (+5 no MySQL), mobile 40 ok.
- App aponta por padrão para `https://baependi.api.edasolutions.com.br` (`mobile/src/api/index.ts`); a tela Configurações ainda permite trocar.
- MySQL pronto: bancos `baependi` e `baependi_teste`, usuário `baependi`.
- `backend/.env` preenchido (senha do banco e JWT). Não versionar.
- Migrations aplicadas no banco `baependi` até `abdc454bd492` (cliente, produto, comanda, itens, eventos).
- App: telas Comandas, Nova comanda, Comanda e Adicionar produto. O botão "Fechar" ainda só avisa que o
  fechamento entra na US2. As telas não foram testadas num celular ou emulador (só lint, testes e bundle).
- Ainda **nada commitado** no git (branch `001-comandas-bar`).
- Próxima tarefa: **T051** (início da US2: fechar comanda com formas de pagamento).
- Para testar a US1 de ponta a ponta: `.venv/bin/flask seed` no backend cria produtos de exemplo e um atendente.

## 1. Apagar o script de criação do banco (tem a senha)

```
rm /root/baependi_bar/criar_banco.sql
```

## 2. Criar o usuário dono no banco real

```
cd /root/baependi_bar/backend
.venv/bin/flask criar-dono
```

Pede nome, usuário e senha no terminal.

## 3. Retomar a implementação no Claude

```
cd /root/baependi_bar
claude
```

E pedir:

```
/speckit-implement continuar a partir do T051
```

## Acesso externo da API (no ar desde 02/12/2026)

`https://baependi.api.edasolutions.com.br` — Traefik (HTTPS) → socat `baependi-api-route` → nginx :8082 →
Gunicorn 127.0.0.1:8020 (serviço `baependi-api`). Arquivos em `backend/deploy/`.

```
systemctl restart baependi-api        # depois de atualizar o código do backend
journalctl -u baependi-api -f         # logs
```

## Comandos úteis

```
# Testes do backend (SQLite)
cd /root/baependi_bar/backend && .venv/bin/python -m pytest -q

# Testes do backend contra o MySQL (usa TEST_DATABASE_URL do .env)
cd /root/baependi_bar/backend && .venv/bin/python -m pytest -q -m mysql

# Aplicar migrations novas
cd /root/baependi_bar/backend && .venv/bin/flask db upgrade

# Testes do app mobile
cd /root/baependi_bar/mobile && npx vitest run
```
