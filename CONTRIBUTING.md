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

## Verificações

| Comando          | Finalidade                                       |
| ---------------- | ------------------------------------------------ |
| `make check`     | Verificar lint e formatação sem alterar arquivos |
| `make lint`      | Verificar apenas lint                            |
| `make format`    | Aplicar formatação                               |
| `make test`      | Executar toda a suíte                            |
| `make test-unit` | Executar testes sem integração                   |

`make check` não executa testes nem verificação de tipos. Testes de integração
exigem Docker e usam PostgreSQL 18 via Testcontainers, separado do banco do
Compose. O CI executa `make check` e `make test`.

A verificação de tipos é opcional e exige `basedpyright` instalado. Ela cobre o
recorte de identidade, usando os stubs locais de PyJWT em `typings/`:

```sh
basedpyright src/aegir_hotel/app.py src/aegir_hotel/core/config.py \
  src/aegir_hotel/core/errors.py src/aegir_hotel/core/transactions.py \
  src/aegir_hotel/modules/identity src/aegir_hotel/security src/aegir_hotel/http
```

## Convenções de código

O código é escrito em inglês. O português fica reservado para termos de domínio
definidos no [glossário](GLOSSARY.md), como `Usuario` e `cadastrar`, e para textos
lidos pelo consumidor da API, como mensagens de erro e documentação OpenAPI.
Consulte o [ADR 0007](docs/adr/0007-idioma-do-codigo.md) para as fronteiras.

## Fluxo de contribuição

1. Escolha uma issue e alinhe o escopo antes de começar.
2. Crie uma branch para o trabalho.
3. Faça as alterações e commits, mantendo documentação e testes pertinentes.
4. Execute `make check` e `make test` antes de abrir o PR. Informe limitações
   ou verificações que não conseguiu executar.
5. Abra um PR com o resumo das mudanças e das verificações, vinculando a issue.
6. Solicite revisão e trate os comentários antes da integração.
