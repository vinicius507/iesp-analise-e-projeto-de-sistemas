# Como contribuir

## Pré-requisitos

- Git e Make.
- Python 3.15, conforme `.python-version`.
- `uv` (o CI usa 0.13.1).
- Docker em execução e Docker Compose com suporte a `up --wait`.
- Portas locais 5432, 8000, 1025 e 8025 disponíveis. O Compose fornece
  PostgreSQL 18 e o Mailpit, que captura os e-mails enviados.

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

4. Abra <http://localhost:8000/api/health>: a resposta esperada é HTTP 200 com
   `{"status":"ok"}`. Isso verifica acesso ao banco, não a versão do schema.
   Consulte a API em <http://localhost:8000/api/docs> (OpenAPI).

   Os e-mails enviados pela API não saem da máquina: leia-os no Mailpit, em
   <http://localhost:8025>. `SMTP_HOST`, `SMTP_PORT` e `EMAIL_REMETENTE` têm
   valores padrão para ele. O envio não tem autenticação nem TLS, portanto não
   o use em produção sem essa complementação
   ([ADR 0019](docs/adr/0019-envio-de-email-sem-garantia-de-entrega.md)).

   Como não há frontend no repositório, o link de recuperação de senha não abre
   uma página: copie o token do e-mail e use-o em `/api/auth/reset-password`,
   na documentação da API.

Para encerrar, use `Ctrl+C` no terminal da API e `make db-down` para parar o
banco e o Mailpit, preservando o volume do banco.

### Criar um recepcionista

Com o banco migrado, crie um usuário administrativo pelo comando:

```sh
make recepcionista nome="Maria Silva" email="maria@example.com"
```

O comando pede a senha duas vezes, sem aceitá-la como argumento nem variável de
ambiente. Em execuções sem terminal interativo, use o stdin. A senha deve seguir
a política de senha forte de cadastro. O comando retorna sucesso somente depois
de inserir o usuário com o perfil `RECEPCIONISTA`; e-mails existentes não criam
outro usuário.

### API em container

O `Dockerfile` empacota a API numa imagem distroless (`cc-debian13:nonroot`),
sem shell nem gerenciador de pacotes, executada pelo usuário `nonroot`. O
Python é o standalone gerenciado pelo `uv`, pois as imagens distroless de
Python não oferecem a versão 3.15. A imagem não tem dependências de
desenvolvimento nem segredos e é configurada somente por variáveis de ambiente.
O `compose.yaml` é só para desenvolvimento (banco e Mailpit). O deploy de
produção, feito pelo Dokploy, usa o `compose.deploy.yaml`, independente do
primeiro: `postgres`, `migrator` e `api`, sem portas publicadas (o Dokploy
roteia o domínio para a porta 8000 da `api`) e sem valores padrão. O
Dokploy precisa fornecer `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`,
`JWT_SECRET`, `AUTH_ORIGIN` (HTTPS), `SMTP_HOST`, `SMTP_PORT` e
`EMAIL_REMETENTE`.

O serviço `migrator` executa `alembic upgrade head` uma vez e encerra. A
`api` só inicia depois que ele termina com sucesso, e as migrations nunca
rodam no startup da aplicação.

Fora do Compose, aplique as migrations com um container próprio, por exemplo
`docker run --rm --env-file <arquivo> <imagem> alembic upgrade head`, antes
de iniciar a API.

## Migrations e tabelas

O schema é definido somente pelas migrations, escritas em SQL e versionadas
pelo Alembic; as classes de tabela usadas nas consultas são geradas a partir
do banco migrado. As regras estão em
[persistência](docs/ARQUITETURA.md#persistência).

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

A migration `init` pode ser reescrita enquanto não houver banco que não possa
ser recriado. Quando ela mudar, ou se o banco local ainda estiver na revisão
antiga `0001_usuarios`, recrie o schema local com `make db-reset`, que apaga o
schema `public` do banco do Compose e aplica todas as migrations.

A migration `0004_catalogo_inicial` carrega o primeiro catálogo do hotel, e a
`0006_catalogo_milos` o troca pelos 6 tipos de Milos: `suite-falesia`,
`suite-falesia-piscina`, `villa-enseada`, `pavilhao-praia`, `villa-familia` e
`residencia-aegir`, com as acomodações 101–124, 201–216, 301–310, 401–406,
501–502 e 601–602. A `0006` falha se houver reserva numa acomodação do catálogo
antigo. Se o banco local já tiver tipos de acomodação com esses códigos ou
acomodações com esses números, rode `make db-reset`.

## Verificações

| Comando          | Finalidade                                               |
| ---------------- | -------------------------------------------------------- |
| `make check`     | Verificar lint, formatação e tipos sem alterar arquivos  |
| `make schema`    | Regenerar as classes de tabela                           |
| `make lint`      | Verificar apenas lint                                    |
| `make typecheck` | Verificar apenas os tipos de `src/`                      |
| `make format`    | Aplicar formatação                                       |
| `make test`      | Executar toda a suíte                                    |
| `make test-unit` | Executar testes sem integração                           |

`make check` não executa testes. Testes de integração
exigem Docker e usam PostgreSQL 18 via Testcontainers, separado do banco do
Compose. O CI executa `make check` e `make test`; os testes de migrations
executam upgrade, downgrade até a base e upgrade de novo e comparam o arquivo
de tabelas regenerado com o commitado. Um teste que depende da fixture
`database_url` é marcado como `integration` automaticamente, e `make test-unit`
roda sem Docker.

`make typecheck` executa o `basedpyright` no modo padrão, em que aviso também
reprova, sobre `src/`, usando os stubs locais de PyJWT em `typings/`. Ele fica
fora do pre-commit, porque analisa o projeto inteiro a cada execução.

## Fluxo de contribuição

1. Escolha uma issue e alinhe o escopo antes de começar.
2. Crie uma branch para o trabalho.
3. Faça as alterações e commits, mantendo documentação e testes pertinentes. Para
   adicionar uma feature, siga a [receita](docs/ADICIONAR-FEATURE.md).
4. Se o PR cria ou muda um ADR ou uma regra de código, atualize o
   [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md).
5. Execute `make check` e `make test` antes de abrir o PR. Informe limitações
   ou verificações que não conseguiu executar.
6. Abra um PR com o resumo das mudanças e das verificações, vinculando a issue e
   preenchendo o checklist do modelo.
7. Solicite revisão e trate os comentários antes da integração.

Para trabalhar em várias branches em paralelo, há o fluxo opcional de
[worktrees](docs/WORKTREES.md).
