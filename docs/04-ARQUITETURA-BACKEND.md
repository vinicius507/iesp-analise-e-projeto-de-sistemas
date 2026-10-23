# Base do backend

Decisões confirmadas na definição da infraestrutura e atualizadas após a adoção de dependências por classe.

A retrospectiva da [issue #2](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/2) registra os trade-offs nos ADRs de [SQLModel](adr/0003-sqlmodel-na-persistencia-assincrona.md), [composição por classe](adr/0004-composicao-por-dependencias-de-classe.md) e [fronteiras e transações](adr/0005-fronteiras-modulares-e-transacoes.md). A infraestrutura toma como referência o commit `6e9fabb`; este documento também descreve a implementação de identidade da issue #1.

## Escopo

A entrega estabelece a infraestrutura executável e a autenticação básica, sem antecipar o esquema completo do [modelo lógico](03-MODELO-LOGICO.md).

Stack: Python 3.15, FastAPI, Pydantic, Pydantic Settings, SQLModel com acesso assíncrono, Psycopg 3 e PostgreSQL 18. Dependências e comandos Python são gerenciados com `uv`; `uv.lock` é versionado.

## Organização e dependências

Usamos camadas dentro de fatias verticais, em vez de pastas globais por camada:

```text
src/aegir_hotel/
├── app.py
├── core/                  # configuração, transações e base DomainError
├── security/              # senhas Argon2 e tokens JWT
├── http/                  # handlers de domínio e validação, CSRF e RequireJSON
└── modules/
    └── <funcionalidade>/
        ├── router.py      # contrato HTTP
        ├── schemas.py     # validação e DTOs Pydantic
        ├── service.py     # casos de uso
        ├── repository.py  # persistência
        ├── errors.py      # exceções independentes da infraestrutura
        └── models.py      # modelos SQLModel de tabela, quando necessários
```

`modules/` é reservado a módulos de domínio e seus adaptadores específicos; a fatia técnica de health existente é preservada. Identidade usa `core/`, `security/` e `http/`, nunca o inverso. A composição em `app.py` registra o mapeamento HTTP fornecido por identidade, conforme o [ADR de fronteiras de domínio, segurança e HTTP](adr/0006-fronteiras-de-dominio-seguranca-e-http.md).

Criar arquivos e módulos somente quando necessários. Não introduzir repositório genérico, interfaces abstratas ou funcionalidades fictícias para preencher a estrutura.

Identificadores de domínio devem estar em português, seguindo o [glossário](../GLOSSARY.md). Conceitos técnicos e infraestrutura podem usar inglês. Documentação e mensagens públicas são escritas em português brasileiro.

A árvore de dependências é construída pelo FastAPI:

```text
Route → Depends(Service) → Depends(Repository) → DatabaseSession
```

- O repository é uma classe que recebe a sessão no `__init__` e expõe métodos de acesso ao banco.
- O service é uma classe que recebe o repository via `Depends` no `__init__`.
- A rota recebe o service via `Depends`; não instancia manualmente a árvore nem acessa o banco diretamente.
- Cada camada declara suas próprias dependências. O repository de health recebe também a configuração do timeout; a rota não acessa `request.app.state` nem repassa configuração ao serviço.
- Modelos de tabela SQLModel são separados dos contratos de entrada e saída. Compartilhar campos é permitido quando fizer sentido, sem expor automaticamente campos persistidos na API. Schemas sem persistência, como os de health, continuam usando `BaseModel` do Pydantic.
- A sessão mantém uma dependência geradora com `yield`, responsável pelo fechamento do recurso.

Aceitamos o acoplamento dos construtores ao mecanismo `Depends` do FastAPI em troca da composição automática. As classes continuam podendo ser instanciadas diretamente com dependências explícitas em testes.

### Identidade e fronteiras dos módulos

O módulo `modules/identity/` é responsável pelo ciclo de vida de usuários: cadastro, credenciais, autenticação, recuperação de senha e, quando implementados, perfil de acesso e desativação. Autenticação é uma capacidade de identidade, não a proprietária isolada do cadastro. Cliente e Recepcionista permanecem perfis de Usuário, sem módulos ou entidades adicionais apenas para separá-los.

Na base versionada de referência existia apenas `modules/health/`. O módulo `modules/identity/` implementa os casos de uso da [issue #1](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1), sem uma etapa separada de movimentação ou criação de arquivos vazios. Nome completo obrigatório faz parte da primeira entrega de autenticação; perfil, idioma e desativação continuam fora. A desativação permanece uma capacidade futura a confirmar: a retirada de `desativado_em` do ERD não decide seu escopo nem sua representação, conforme a pendência no modelo lógico. A mudança do pacote Python não altera as rotas `/api/auth` previstas no ADR de cookies.

As fronteiras seguem estas convenções, sem fiscalização automatizada de dependências por enquanto:

- Cada modelo de tabela SQLModel pertence ao módulo responsável pelos seus dados, em `models.py` ou em um pacote local quando necessário. Não há pacote global de modelos de negócio.
- Somente o módulo responsável altera suas entidades. Modelos e repositories são detalhes internos, não pontos de acesso para outros módulos.
- Integrações devem ter contratos explícitos e não expor objetos ORM. A organização das fatias verticais e a forma desses contratos serão discutidas com o primeiro caso concreto; não se estabelece uma fachada obrigatória de serviços nem se criam interfaces ou arquivos públicos antecipadamente.
- Regras de cada capacidade permanecem no módulo responsável. Identidade informa identidade e perfil; isso não centraliza nela regras como a autorização para cancelar uma reserva específica.
- PostgreSQL, `Base`, metadata e histórico de migrations continuam compartilhados. FKs entre módulos são permitidas; não substituem validações de negócio ou autorização. Evitar relacionamentos ORM que atravessem fronteiras, preferindo referências por ID.
- O Alembic pode importar os módulos de modelos para compor o metadata. Esse registro de infraestrutura não concede acesso irrestrito entre funcionalidades.

A direção continua sendo fatias verticais, sem fixar agora sua granularidade ou todo o mapa futuro de módulos. Criar novas divisões somente quando houver casos de uso concretos, sem pastas vazias para antecipar o sistema completo.

### Objetos internos de identidade

O desenho de identidade usa `modules/identity/domain.py` para tipos validados e objetos Pydantic independentes de FastAPI e SQLModel. `schema.py` contém os contratos HTTP explícitos; `models.py` contém `UsuarioEntity`, a entidade de persistência. O sufixo `Entity` identifica persistência nesta convenção, não uma entidade de domínio. O pacote Python é `src/aegir_hotel/modules/identity/`, não o caminho antigo `src/bara_hotel/modules/identidade/` citado na issue.

- `NomeUsuario` remove espaços nas extremidades e valida 3–125 caracteres, preservando espaços internos e sem exigir quantidade de palavras. O banco exige `NOT NULL` e máximo de 125 via `varchar`, sem garantir mínimo ou normalização.
- `SenhaCadastro` valida 8–128 caracteres sem trim nem composição obrigatória. Login recebe `SecretStr` sem reaplicar a política de cadastro.
- `CredenciaisUsuario` contém somente `usuario_id` e `senha_hash`, omitindo o hash do `repr`. Não é um contrato público: omitir do `repr` não impede serialização.
- `IdentificacaoUsuario` contém `id`, `nome`, `email`, `criado_em` e `atualizado_em`, preservando os timestamps do contrato público. Os dois objetos internos são imutáveis (`frozen=True`). `UsuarioPublico` declara explicitamente os campos de resposta, sem herdar de objetos internos.
- Aceitamos repetição de campos e mapeamentos explícitos; compartilhamos regras e constantes, não uma base universal de DTO, domínio e tabela. Anotações de parâmetros comuns não executam validação: futuras entradas não HTTP também precisam construir objetos validados.

Contratos do repositório implementado: busca de credenciais por e-mail retorna `CredenciaisUsuario | None`; busca de identificação por ID retorna `IdentificacaoUsuario | None`; criação recebe parâmetros nomeados `nome`, `email` e `senha_hash` e retorna `IdentificacaoUsuario`. Consultas selecionam somente as colunas necessárias, sem devolver ORM ao serviço. O serviço delega hashes Argon2id a `SenhaService`, que executa fora do event loop, e delimita a transação com `TransactionService.begin()`, injetado separadamente do repositório. Ambos recebem a mesma `DatabaseSession` pelo cache de dependências da requisição. `TransactionService`, em `core/transactions.py`, cuida de commit/rollback e traduz violações de unicidade, inclusive no commit, para `UniqueConstraintViolationError`; o serviço de identidade traduz somente a constraint de e-mail para `EmailJaCadastrado`. Repositórios não implementam métodos transacionais: apenas consultam, escrevem e podem fazer `flush`. Não criar entidade de domínio completa, mapper genérico ou interfaces sem necessidade concreta.

Os tipos declarativos preservam códigos e parâmetros de erros Pydantic para a tradução HTTP da issue #3, implementada separadamente do handler de erros de domínio. A entidade está registrada no Alembic; a migration `0001_usuarios` cria somente usuários e o índice único de `lower(email)`. Testes HTTP e de constraints executam com PostgreSQL real.

## Persistência com SQLModel

SQLModel é a API preferencial para modelos e consultas. Os modelos de tabela devem herdar de `core.database.Base`, com `table=True`. Essa base compartilha um único metadata da aplicação com o Alembic e preserva as convenções de nomes para índices e constraints; checks exigem nome explícito.

A sessão é `sqlmodel.ext.asyncio.session.AsyncSession`, configurada com `expire_on_commit=False`. Consultas usam `exec()`; o health executa `select(literal_column("1"))`, equivalente a `SELECT 1`.

SQLModel usa SQLAlchemy internamente, não o substitui como dependência. Imports diretos permanecem onde necessários: criação do engine e da fábrica de sessões async, exceções, suporte ao Alembic e APIs sem equivalente público no SQLModel. Mantemos `sqlalchemy[asyncio]` declarado para esses usos. Não criamos wrappers apenas para esconder imports.

A adoção inicial preparou a infraestrutura; a issue #1 acrescenta a primeira tabela e a autenticação.

## Erros e transações

O repository traduz falhas conhecidas da persistência em exceções de domínio/aplicação, sem tipos SQLAlchemy no contrato consumido pelo service. Preservar a causa com `raise ... from exc`, sem expor credenciais, SQL ou mensagens brutas ao cliente.

O service trata essas exceções para produzir o resultado do caso de uso. Erros de programação não devem ser convertidos indiscriminadamente em indisponibilidade.

Erros esperados de identidade herdam de `DomainError`, com mensagens públicas seguras e sem status HTTP. O módulo fornece o mapeamento explícito: `CredenciaisInvalidas` e `NaoAutorizado` → 401; `EmailJaCadastrado` → 409. A composição registra o handler em `http/errors.py`, que responde `{"detail": "..."}` somente para tipos mapeados. `Tokens` sinaliza `InvalidTokenError` técnico; `Autenticacao`, em identidade, traduz para `NaoAutorizado`. Falhas inesperadas não são capturadas indiscriminadamente.

Na fatia técnica de health, `HealthRepository` traduz falhas SQLAlchemy, de conexão e timeout para `DatabaseUnavailableError`. `HealthService` trata somente essa exceção e retorna o DTO apropriado.

O engine é compartilhado pela aplicação e descartado no shutdown. Cada requisição recebe sua própria sessão. Nos casos de uso de escrita, o serviço delimita a operação transacional; repositórios podem fazer `flush`, mas não commits independentes. A dependência de sessão não faz commit automático.

Quando uma operação exigir atomicidade entre etapas ou módulos, todas as escritas participantes devem ocorrer em uma única transação, delimitada pelo caso de uso coordenador. Etapas internas não fazem commits independentes. A composição concreta desse fluxo será definida no primeiro caso de escrita que precisar dele; esta definição não introduz Unit of Work, eventos ou outro mecanismo transacional.

O health check executa apenas uma consulta, sem commit ou bloco transacional explícito. A transação implícita de leitura é encerrada ao fechar a sessão. O cadastro demonstra a coordenação de escrita usando `TransactionService`, com tradução de falhas de commit e sem alterar health.

### Validação de entrada HTTP

A [issue #3](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/3#issuecomment-6356472639) separa erro de validação de entrada de erro de domínio. `app.py` registra explicitamente o handler de `RequestValidationError` de `http/validation.py`. Ele atende corpo, query, parâmetros de rota e headers, sem capturar `ResponseValidationError`, `ValidationError` interno ou falhas de programação como erro do cliente.

A resposta é HTTP 422, com `detail` como lista de objetos contendo somente `loc` (lista de strings/inteiros), `type` e `msg`. Exemplo:

```json
{
  "detail": [
    {
      "loc": ["body", "senha"],
      "type": "too_short",
      "msg": "Deve conter pelo menos 8 caracteres."
    }
  ]
}
```

O catálogo cobre apenas as necessidades atuais:

| Código | Mensagem |
| --- | --- |
| `missing` | Campo obrigatório. |
| `string_type` | Deve ser um texto. |
| `string_too_short`, `too_short` de SecretStr | Deve conter pelo menos N caracteres. |
| `string_too_long`, `too_long` de SecretStr | Deve conter no máximo N caracteres. |
| `email_invalid` | Endereço de e-mail inválido. |
| `json_invalid` | JSON inválido. |
| `model_attributes_type` | O corpo deve ser um objeto JSON. |

Somente limites inteiros não negativos de `min_length`/`max_length` entram na formatação; booleanos não são aceitos como limites. Os códigos genéricos de comprimento são traduzidos para caracteres somente com o contexto `field_type=Value`, emitido por `SecretStr`; coleções não recebem essa mensagem. Códigos desconhecidos e parâmetros ausentes/inválidos usam “Valor inválido.”, preservando o código. Contexto adicional é ignorado.

`EmailEntrada`, em `modules/identity/schema.py`, envolve somente `EmailStr` e identifica sua falha de formato como `email_invalid`. Não reconhece mensagens em inglês nem nomes de campos, e não traduz todo `value_error` como e-mail. Preserva normalização, obrigatoriedade, erros de tipo e `format: email`. Objetos internos e respostas continuam usando `EmailStr`.

Códigos são contrato público: atualizações do Pydantic exigem verificar os testes de compatibilidade. Consumidores devem usar `type` e `loc`, não comparar o texto de `msg`. As mensagens são fixas em pt-BR, sem negociação de idioma. A remoção do requisito de localização dos demais artefatos está no rascunho [#4](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/4).

O handler não retorna `input`, corpo, `ctx` ou mensagens internas, nem registra dados sensíveis em logs. `RespostaValidacao` e `ErroValidacao` definem o contrato publicado de 422 em cadastro/login; rotas sem essa validação não anunciam 422 indiscriminadamente. Regras de senha de cadastro não se aplicam ao login. Erros de domínio/HTTP mantêm seu `detail` textual.

## Configuração e ambiente local

- `Settings` usa `pydantic-settings`, variáveis de ambiente e `.env` opcional.
- Campos obrigatórios usam `Field(default=...)`.
- `DATABASE_URL` é obrigatória e utiliza o esquema `postgresql+psycopg`.
- Configuração inválida impede a criação da aplicação. Banco temporariamente indisponível não impede a inicialização.
- `.env` não é versionado; `.env.example` contém somente exemplos locais.
- PostgreSQL 18 roda via Docker Compose, com volume persistente e porta publicada somente em localhost. As credenciais do Compose são exclusivas de desenvolvimento.
- A aplicação roda no host com `uv`. Extensões como `pgvector` e `btree_gist` entram quando necessárias às funcionalidades correspondentes.

## Health check

Somente `GET /health`, com consulta `SELECT 1` e timeout configurável:

- HTTP 200: `{"status": "ok"}`.
- HTTP 503: `{"status": "error", "message": "Não foi possível acessar o banco de dados."}`.

A resposta Pydantic é uma união discriminada por `status`. A verificação comprova acesso ao banco, não a atualização do schema. Não há endpoints separados de liveness e readiness nesta entrega.

## Migrations e comandos

Alembic usa engine assíncrono e `Base.metadata`, compartilhado pelos modelos SQLModel da aplicação. O template importa `sqlmodel` para suportar tipos como `AutoString` nas revisões geradas. Ao introduzir modelos, seus módulos precisam ser importados em `migrations/env.py` para participar do autogenerate.

Migrations são executadas explicitamente, nunca na inicialização da API. O histórico começa com a primeira mudança real de schema, sem revisão vazia artificial. Revisões geradas exigem revisão humana, especialmente para constraints e extensões.

| Comando                         | Objetivo                                           |
| ------------------------------- | -------------------------------------------------- |
| `make setup`                    | Sincronizar dependências e instalar hooks          |
| `make dev`                      | Executar API com reload                            |
| `make db-up` / `make db-down`   | Subir/parar banco local, preservando o volume      |
| `make migration message="..."`  | Gerar revisão por autogenerate                     |
| `make migrate`                  | Aplicar `upgrade head`                             |
| `make downgrade revision="..."` | Reverter para destino explícito                    |
| `make migration-status`         | Exibir revisão atual e heads                       |
| `make lint` / `make format`     | Verificar lint / aplicar formatação                |
| `make check`                    | Verificar lint e formatação sem modificar arquivos |
| `make test`                     | Executar todos os testes                           |
| `make test-unit`                | Executar testes sem integração                     |

O teste das migrations reais executa o histórico versionado sem gerar revisões. O histórico agora inclui a tabela de usuários e o índice único de e-mail, e `alembic check` verifica a correspondência com o metadata. Separadamente, o teste isolado de SQLModel gera uma revisão somente em diretório temporário para validar o template, upgrade e downgrade; essa revisão nunca entra no histórico da aplicação.

## Qualidade e testes

- Ruff executa lint (`E4`, `E7`, `E9`, `F`, `I`, `UP`, `B`) e formatação.
- Hooks locais executam `ruff check --fix` e `ruff format` por `uv run --locked`, usando a versão do lockfile.
- O CI no GitHub Actions verifica sem corrigir arquivos e executa todos os testes.
- pytest usa PostgreSQL 18 via Testcontainers, com um container por sessão de testes. Não usa o banco do Compose nem exige URL manual de banco de testes.
- Testes de integração exigem Docker acessível e falham com orientação quando indisponível; não são ignorados silenciosamente.
- O runner Linux do CI usa Testcontainers, sem serviço PostgreSQL paralelo.
- Os testes cobrem configuração, contrato HTTP, timeout, tradução de erros, overrides de dependências por classe e migrations reais.
- Um modelo SQLModel exclusivo de teste, com registry e metadata isolados, valida mapeamento, convenções, persistência/consulta async e rollback ao fechar sessão sem commit. Ele nunca é registrado no metadata da aplicação.
- O teste de autogenerate detecta a tabela e o índice isolados, renderiza uma revisão em diretório temporário com o template real e executa upgrade/downgrade no PostgreSQL. Verifica ausência de diferenças após o upgrade e detecção da tabela após o downgrade. Não adiciona revisão ao histórico da aplicação nem substitui o teste das migrations reais.

Ruff não substitui testes nem verificação estática de tipos. Os stubs locais de PyJWT estão em `typings/`; `basedpyright src/aegir_hotel/app.py src/aegir_hotel/core/config.py src/aegir_hotel/core/errors.py src/aegir_hotel/core/transactions.py src/aegir_hotel/modules/identity src/aegir_hotel/security src/aegir_hotel/http` verifica o recorte de identidade quando o verificador estiver instalado.

## Autenticação implementada

A [issue #1](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1) especifica a autenticação básica para a demonstração acadêmica, implementada em `modules/identity/`, com cadastro, login, identificação do usuário autenticado, renovação e logout sob `/api/auth`. O contrato de health permanece `GET /health`, inclusive após essa entrega. Os trade-offs estão nos ADRs de [JWTs stateless](adr/0001-autenticacao-jwt-stateless.md) e [cookies na mesma origem](adr/0002-autenticacao-exclusiva-por-cookies.md).

`SenhaService` recebe texto e não reaplica a política de cadastro no login. Um hash fictício Argon2 válido é gerado uma vez no lifespan, com os mesmos parâmetros de hashes reais, antes de aceitar requisições. Conta inexistente também passa por verificação, mas nunca autentica, mesmo se ela retornar sucesso. É mitigação de diferenças de falha, não garantia de tempo constante; o conflito no cadastro ainda permite enumeração.

`AuthCookies` é composto por requisição com Request, Response e configuração. Centraliza leitura, emissão e remoção sem validar JWT ou consultar usuários. `RequireJSON` está nas rotas de cadastro/login; CSRF independe de caminhos e é executado antes, preservando a precedência 403 sobre 415. Cookies, prazos e limitações de revogação permanecem os mesmos.

Rate limiting (incluindo SlowAPI, limites configuráveis e respostas `429`), preparação para produção e padronização global do prefixo `/api` ficam fora da #1. São assuntos adiados, sem requisitos de implementação nesta entrega. A revisão documental das decisões anteriores de stack e arquitetura é acompanhada na [issue #2](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/2), sem ampliar o escopo da autenticação.

## Limites e continuidade

Permanecem fora desta etapa: reservas e demais funcionalidades de negócio, esquema completo, extensões antecipadas e `CONTRIBUTING.md`. As decisões de negócio pendentes continuam registradas no modelo lógico; esta base não as resolve implicitamente.

Na implementação inicial, as ferramentas do servidor de documentação externa não estavam disponíveis. Na adoção de SQLModel, consultamos essas ferramentas para verificar a [relação com SQLAlchemy/Pydantic](https://sqlmodel.tiangolo.com/features/), a [separação de modelos](https://sqlmodel.tiangolo.com/tutorial/fastapi/multiple-models/) e o [exemplo oficial de sessão async](https://github.com/fastapi/sqlmodel/blob/main/tests/test_asyncio.py). A compatibilidade também é validada localmente com PostgreSQL 18 via Testcontainers.
