# FinanceApp SaaS

Aplicação SaaS de controle financeiro pessoal com React, FastAPI, PostgreSQL, JWT e Docker.

## Recursos

- Cadastro público de usuários
- Login JWT
- Dados isolados por usuário
- Entradas e saídas
- Cartões de crédito
- Lançamento inteligente por texto natural
- Dashboard com gráficos coloridos
- Docker Compose local
- Estrutura inicial para Azure Container Apps

## Subir localmente

```bash
cp .env.example .env
docker compose up -d --build
```

Acesse:

```txt
http://localhost:8080
```

## Primeiro uso

Crie uma conta na tela de cadastro e faça login.

## Comandos úteis

```bash
docker compose ps
docker compose logs -f backend
docker compose logs -f nginx
docker compose down -v
```

## Produção

Antes de publicar:

- altere `JWT_SECRET_KEY`;
- use senha forte no PostgreSQL;
- use Azure Database for PostgreSQL;
- habilite HTTPS;
- configure domínio;
- configure backup;
- configure CORS com o domínio real.
