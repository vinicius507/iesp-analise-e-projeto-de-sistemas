# Como contribuir

## Pré-requisitos

- Git e Make.
- Python 3.15, conforme `.python-version`.
- `uv` (o CI usa 0.13.1).
- Docker em execução e Docker Compose com suporte a `up --wait`.
- Portas locais 5432 e 8000 disponíveis. O Compose fornece PostgreSQL 18.

> [!IMPORTANT]
>
> Instalação das ferramentas e adaptações de terminal para Windows, macOS ou
> Linux ficam a cargo do contribuinte; os comandos abaixo não são tutoriais por
> sistema.

## Setup e execução

1. Clone o repositório e entre na pasta:

   ```sh
   git clone https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas.git
   cd iesp-analise-e-projeto-de-sistemas
   make setup
   ```

   `make setup` executa `uv sync --locked` e instala os hooks de pre-commit.

2. Copie `.env.example` para `.env` **somente se `.env` ainda não existir**.
   Gere um segredo local e preencha `JWT_SECRET` no `.env`:

   ```sh
   uv run --locked python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   O segredo exige pelo menos 32 caracteres. Não versione nem compartilhe `.env`
   ou o segredo. A `DATABASE_URL` do exemplo corresponde às credenciais locais
   padrão do Compose, destinadas apenas a desenvolvimento. Se já houver uma
   configuração ou banco local, preserve-os e confira a correspondência das
   credenciais; não remova volumes para refazer o setup.

   Mantenha `AUTH_ORIGIN=http://localhost:8000` e `AUTH_ALLOW_LOCAL_HTTP=true`
   para a demonstração HTTP local. Um frontend deve usar a mesma origem,
   incluindo porta; não há CORS permissivo.

3. Suba o banco, aplique as migrations e inicie a API:

   ```sh
   make db-up
   make migrate
   make dev
   ```

   Migrations são explícitas: iniciar a API não as aplica automaticamente.

4. Abra <http://localhost:8000/health>: a resposta esperada é HTTP 200 com
   `{"status":"ok"}`. Isso verifica acesso ao banco, não a versão do schema.
   Consulte a API em <http://localhost:8000/docs> (OpenAPI).

Para encerrar, use `Ctrl+C` no terminal da API e `make db-down` para parar o
banco, preservando seu volume.

## Migrations e tabelas

O schema é definido somente pelas migrations, escritas em SQL e versionadas
pelo Alembic; as classes de tabela usadas nas consultas são geradas a partir
do banco migrado. Consulte o [ADR 0014](docs/adr/0014-migrations-em-sql-e-tabelas-geradas.md).

1. Crie a revisão:

   ```sh
   make migration name=reservas message="Criar reservas."
   ```

   Em `migrations/versions/`, o alvo gera `NNNN_reservas.py`, que apenas
   executa os arquivos irmãos, e os vazios `NNNN_reservas.up.sql` e
   `NNNN_reservas.down.sql`.

2. Escreva o SQL do upgrade e do downgrade. O downgrade é obrigatório. O SQL
   passa por `text()`: escape `:nome` dentro de literais (`::tipo` não é
   afetado). Comandos que não rodam em transação, como
   `CREATE INDEX CONCURRENTLY`, ficam num `.sql` próprio, executado na revisão
   dentro de `with op.get_context().autocommit_block():`.

3. Aplique com `make migrate` e confira com `make downgrade revision=-1` e um
   novo `make migrate`. `uv run --locked alembic upgrade head --sql` mostra o
   SQL sem aplicá-lo.

4. Regenere as tabelas com `make schema` e commite `src/aegir_hotel/core/tables.py`
   junto com a migration. Por padrão, o alvo sobe um PostgreSQL efêmero com as
   migrations do working tree, como os testes; `make schema DATABASE_URL=...`
   introspecta outro banco. Nunca edite o arquivo gerado: os testes falham se
   ele divergir do `head`.

Nos repositories, consulte as classes geradas com SQLAlchemy 2 e devolva
objetos de domínio:

- padrão: `select(Tabela)` + `scalars()` e
  `Dominio.model_validate(obj, from_attributes=True)`;
- projeções pequenas e agregações (`count`, `exists`): desempacote a tupla
  (`id, email = row`), pois `row.atributo` não é tipado;
- projeção validada direto para o domínio só quando trazer a linha inteira for
  caro de verdade.

Todo `UPDATE` define `atualizado_em = func.now()`; não há trigger.

A migration `init` pode ser reescrita enquanto não houver banco que não possa
ser recriado. Quando ela mudar, ou se o banco local ainda estiver na revisão
antiga `0001_usuarios`, recrie o schema local com `make db-reset`, que apaga o
schema `public` do banco do Compose e aplica todas as migrations.

## Worktrees com worktrunk

O [worktrunk](https://worktrunk.dev) (`wt`) permite trabalhar em várias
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
`make migrate` e `make dev` como no setup. `wt list` mostra a URL da API de
cada worktree. A worktree principal mantém o `.env` manual e as portas 5432 e
8000.

Remova worktrees com `wt remove` ou `wt step prune`: antes da remoção, o hook
executa `docker compose down -v`, apagando containers e volume da worktree.
Worktrees apagadas de outra forma (`git worktree remove`, `rm -rf`) deixam
recursos Docker órfãos. Liste-os com `wt docker-gc` e remova-os com
`wt docker-gc --apply`.

## Verificações

| Comando          | Finalidade                                       |
| ---------------- | ------------------------------------------------ |
| `make check`     | Verificar lint e formatação sem alterar arquivos |
| `make schema`    | Regenerar as classes de tabela                   |
| `make lint`      | Verificar apenas lint                            |
| `make format`    | Aplicar formatação                               |
| `make test`      | Executar toda a suíte                            |
| `make test-unit` | Executar testes sem integração                   |

`make check` não executa testes nem verificação de tipos. Testes de integração
exigem Docker e usam PostgreSQL 18 via Testcontainers, separado do banco do
Compose. O CI executa `make check` e `make test`; os testes de migrations
executam upgrade, downgrade até a base e upgrade de novo e comparam o arquivo
de tabelas regenerado com o commitado.

A verificação de tipos é opcional e exige `basedpyright` instalado. Ela cobre o
recorte de identidade, usando os stubs locais de PyJWT em `typings/`:

```sh
basedpyright src/aegir_hotel/app.py src/aegir_hotel/core/config.py \
  src/aegir_hotel/core/errors.py src/aegir_hotel/core/transactions.py \
  src/aegir_hotel/core/database.py src/aegir_hotel/core/tables.py \
  src/aegir_hotel/modules/identity src/aegir_hotel/http
```

## Convenções de código

O código é escrito em inglês. O português fica reservado para termos de domínio
definidos no [glossário](GLOSSARY.md), como `Usuario` e `cadastrar`, e para textos
lidos pelo consumidor da API, como mensagens de erro e documentação OpenAPI.
Consulte o [ADR 0007](docs/adr/0007-idioma-do-codigo.md) para as fronteiras.

## Documentação da API

A documentação OpenAPI, publicada em `/docs` e `/redoc`, é gerada das próprias
rotas. Ao criar uma rota:

1. Use o `APIRouter` de `aegir_hotel.http.routing`, não o do FastAPI. Ele trata
   e documenta as exceções declaradas e o 422 de validação. Dependências comuns
   ficam no router do módulo: as passadas em
   `app.include_router(..., dependencies=...)` não são tratadas.
2. Declare `summary` e `description` em português, com os termos do
   [glossário](GLOSSARY.md). O `operationId` é o nome da função da rota, que
   segue o [ADR 0007](docs/adr/0007-idioma-do-codigo.md).
3. Declare `response_description` com o resultado da operação, como
   `"Usuário cadastrado."`, e um exemplo de sucesso em `responses` quando a
   resposta tiver corpo.
4. Declare as exceções traduzidas para HTTP com `@handles_exception`, abaixo de
   `@router.<método>`; acima dele, o decorator não tem efeito. Declare no
   endpoint o que ele lança e na dependência o que ela lança: toda rota que
   usar a dependência trata e documenta a exceção. A descrição padrão é a
   mensagem pública da exceção, então ela deve ser instanciável sem argumentos;
   use `description=` quando a mensagem não bastar. Uma mesma exceção tem um
   único status em todo o app.
5. Declare exemplos de entrada no schema de entrada (`json_schema_extra`) e
   descrições de campo nos objetos de domínio expostos, sem exemplos no
   domínio, conforme o [ADR 0010](docs/adr/0010-objetos-de-dominio-como-saida-http.md).

```python
@router.post(
    "/register",
    summary="Cadastrar usuário",
    description="Cadastra um usuário a partir do nome e das credenciais.",
    status_code=201,
    response_description="Usuário cadastrado.",
    responses={201: {"content": {"application/json": {"example": USUARIO_EXAMPLE}}}},
)
@handles_exception(EmailJaCadastrado, status_code=409)
async def register(...) -> Usuario: ...
```

`tests/test_openapi.py` e `tests/test_errors.py` falham se uma operação ficar
sem resumo ou descrição, se restar uma descrição padrão em inglês do FastAPI, se
uma tag não tiver descrição, se uma rota não usar o `APIRouter` do projeto ou se
uma exceção declarada não aparecer no schema. Tags novas são descritas em
`TAGS`, no `router.py` do módulo, e incluídas em `TAGS`, em `app.py`.

## Fluxo de contribuição

1. Escolha uma issue e alinhe o escopo antes de começar.
2. Crie uma branch para o trabalho.
3. Faça as alterações e commits, mantendo documentação e testes pertinentes.
4. Execute `make check` e `make test` antes de abrir o PR. Informe limitações
   ou verificações que não conseguiu executar.
5. Abra um PR com o resumo das mudanças e das verificações, vinculando a issue.
6. Solicite revisão e trate os comentários antes da integração.
