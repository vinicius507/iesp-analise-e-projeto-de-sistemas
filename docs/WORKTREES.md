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
3. gera o `.env` com `scripts/worktree_env.py`: portas da API e do PostgreSQL
   derivadas da branch, usuário e banco próprios, senha e `JWT_SECRET`
   aleatórios e `COMPOSE_PROJECT_NAME` exclusivo. Um `.env` existente não é
   sobrescrito.

O banco não sobe automaticamente: na worktree, use `make db-up`,
`make migrate` e `make dev` como no [setup](../CONTRIBUTING.md#setup-e-execução). `wt list` mostra a URL da API de
cada worktree. A worktree principal mantém o `.env` manual e as portas 5432 e
8000.

Remova worktrees com `wt remove` ou `wt step prune`: antes da remoção, o hook
executa `docker compose down -v`, apagando containers e volume da worktree.
Worktrees apagadas de outra forma (`git worktree remove`, `rm -rf`) deixam
recursos Docker órfãos. Liste-os com `wt docker-gc` e remova-os com
`wt docker-gc --apply`.
