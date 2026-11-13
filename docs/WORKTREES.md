# Worktrees com worktrunk

Este fluxo é opcional. O [worktrunk](https://worktrunk.dev) (`wt`) permite trabalhar em várias
branches em paralelo, cada uma em sua worktree, com API e banco isolados. A
configuração está em `.config/wt.toml`. Na primeira execução, revise e aprove
os hooks do projeto:

```sh
wt config approvals add
```

Ao criar uma worktree com `wt switch --create <branch>`, o worktrunk:

1. executa `uv sync --locked`;
2. copia os arquivos ignorados listados em `.worktreeinclude`;
3. gera o `.env` com `scripts/worktree_env.py`: portas da API, do PostgreSQL e
   do Mailpit derivadas da branch, usuário e banco próprios, senha e `JWT_SECRET`
   aleatórios e `COMPOSE_PROJECT_NAME` exclusivo. Um `.env` existente não é
   sobrescrito.

O banco não sobe automaticamente: na worktree, use `make db-up`,
`make migrate` e `make dev` como no [setup](../CONTRIBUTING.md#setup-e-execução). `wt list` mostra a URL da API de
cada worktree. A worktree principal mantém o `.env` manual e as portas 5432,
8000, 1025 e 8025. Um `.env` gerado antes do Mailpit não tem as portas dele:
acrescente `SMTP_PORT` e `MAILPIT_UI_PORT` para usar mais de uma dessas
worktrees ao mesmo tempo.

Remova worktrees com `wt remove` ou `wt step prune`: antes da remoção, o hook
executa `docker compose --profile '*' down -v`, apagando containers, inclusive
os da API em container, e volume da worktree.
Worktrees apagadas de outra forma (`git worktree remove`, `rm -rf`) deixam
recursos Docker órfãos. Liste-os com `wt docker-gc` e remova-os com
`wt docker-gc --apply`.
