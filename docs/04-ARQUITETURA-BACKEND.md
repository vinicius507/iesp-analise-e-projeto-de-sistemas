# Base do backend

Decisões confirmadas na definição da infraestrutura e atualizadas após a adoção de dependências por classe.

A retrospectiva da [issue #2](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/2) registra os trade-offs nos ADRs de [SQLModel](adr/0003-sqlmodel-na-persistencia-assincrona.md), [composição por classe](adr/0004-composicao-por-dependencias-de-classe.md) e [fronteiras e transações](adr/0005-fronteiras-modulares-e-transacoes.md). Esta descrição da base implementada toma como referência o commit `6e9fabb`; decisões futuras estão identificadas separadamente.

## Escopo

A entrega estabelece a infraestrutura executável, sem implementar funcionalidades de negócio ou antecipar o esquema completo do [modelo lógico](03-MODELO-LOGICO.md).

Stack: Python 3.15, FastAPI, Pydantic, Pydantic Settings, SQLModel com acesso assíncrono, Psycopg 3 e PostgreSQL 18. Dependências e comandos Python são gerenciados com `uv`; `uv.lock` é versionado.

## Organização e dependências

Usamos camadas dentro de fatias verticais, em vez de pastas globais por camada:

```text
src/aegir_hotel/
├── app.py
├── core/                  # configuração e infraestrutura compartilhada
└── modules/
    └── <funcionalidade>/
        ├── router.py      # contrato HTTP
        ├── schemas.py     # validação e DTOs Pydantic
        ├── service.py     # casos de uso
        ├── repository.py  # persistência
        ├── errors.py      # exceções independentes da infraestrutura
        └── models.py      # modelos SQLModel de tabela, quando necessários
```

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

O módulo `modules/identidade/` é responsável pelo ciclo de vida de usuários: cadastro, credenciais, autenticação, recuperação de senha e, quando implementados, perfil de acesso e desativação. Autenticação é uma capacidade de identidade, não a proprietária isolada do cadastro. Cliente e Recepcionista permanecem perfis de Usuário, sem módulos ou entidades adicionais apenas para separá-los.

Na base versionada de referência, existe apenas a fatia `modules/health/`: não há `modules/auth/`, `modules/identidade/` ou esboço de `UsuariosRepository` a mover. Esta definição é documental e não cria modelo `Usuario`, migrations ou operações de negócio. O módulo `modules/identidade/` será criado com os casos de uso da [issue #1](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1), sem uma etapa separada de movimentação ou criação de arquivos vazios. Nome, perfil, idioma e desativação continuam fora da primeira entrega de autenticação. A desativação permanece uma capacidade futura a confirmar: a retirada de `desativado_em` do ERD não decide seu escopo nem sua representação, conforme a pendência no modelo lógico. A mudança do pacote Python não altera as rotas `/api/auth` previstas no ADR de cookies.

As fronteiras seguem estas convenções, sem fiscalização automatizada de dependências por enquanto:

- Cada modelo de tabela SQLModel pertence ao módulo responsável pelos seus dados, em `models.py` ou em um pacote local quando necessário. Não há pacote global de modelos de negócio.
- Somente o módulo responsável altera suas entidades. Modelos e repositories são detalhes internos, não pontos de acesso para outros módulos.
- Integrações devem ter contratos explícitos e não expor objetos ORM. A organização das fatias verticais e a forma desses contratos serão discutidas com o primeiro caso concreto; não se estabelece uma fachada obrigatória de serviços nem se criam interfaces ou arquivos públicos antecipadamente.
- Regras de cada capacidade permanecem no módulo responsável. Identidade informa identidade e perfil; isso não centraliza nela regras como a autorização para cancelar uma reserva específica.
- PostgreSQL, `Base`, metadata e histórico de migrations continuam compartilhados. FKs entre módulos são permitidas; não substituem validações de negócio ou autorização. Evitar relacionamentos ORM que atravessem fronteiras, preferindo referências por ID.
- O Alembic pode importar os módulos de modelos para compor o metadata. Esse registro de infraestrutura não concede acesso irrestrito entre funcionalidades.

A direção continua sendo fatias verticais, sem fixar agora sua granularidade ou todo o mapa futuro de módulos. Criar novas divisões somente quando houver casos de uso concretos, sem pastas vazias para antecipar o sistema completo.

## Persistência com SQLModel

SQLModel é a API preferencial para modelos e consultas. Os modelos de tabela devem herdar de `core.database.Base`, com `table=True`. Essa base compartilha um único metadata da aplicação com o Alembic e preserva as convenções de nomes para índices e constraints; checks exigem nome explícito.

A sessão é `sqlmodel.ext.asyncio.session.AsyncSession`, configurada com `expire_on_commit=False`. Consultas usam `exec()`; o health executa `select(literal_column("1"))`, equivalente a `SELECT 1`.

SQLModel usa SQLAlchemy internamente, não o substitui como dependência. Imports diretos permanecem onde necessários: criação do engine e da fábrica de sessões async, exceções, suporte ao Alembic e APIs sem equivalente público no SQLModel. Mantemos `sqlalchemy[asyncio]` declarado para esses usos. Não criamos wrappers apenas para esconder imports.

A adoção prepara a infraestrutura antes do primeiro modelo de negócio. Não cria tabelas, migrations ou funcionalidades de autenticação.

## Erros e transações

O repository traduz falhas conhecidas da persistência em exceções de domínio/aplicação, sem tipos SQLAlchemy no contrato consumido pelo service. Preservar a causa com `raise ... from exc`, sem expor credenciais, SQL ou mensagens brutas ao cliente.

O service trata essas exceções para produzir o resultado do caso de uso. Erros de programação não devem ser convertidos indiscriminadamente em indisponibilidade.

Na fatia técnica de health, `HealthRepository` traduz falhas SQLAlchemy, de conexão e timeout para `DatabaseUnavailableError`. `HealthService` trata somente essa exceção e retorna o DTO apropriado.

O engine é compartilhado pela aplicação e descartado no shutdown. Cada requisição recebe sua própria sessão. Para futuros casos de uso de escrita, o serviço delimita a operação transacional; repositórios podem fazer `flush`, mas não commits independentes. A dependência de sessão não faz commit automático.

Quando uma operação exigir atomicidade entre etapas ou módulos, todas as escritas participantes devem ocorrer em uma única transação, delimitada pelo caso de uso coordenador. Etapas internas não fazem commits independentes. A composição concreta desse fluxo será definida no primeiro caso de escrita que precisar dele; esta definição não introduz Unit of Work, eventos ou outro mecanismo transacional.

O health check executa apenas uma consulta, sem commit ou bloco transacional explícito. A transação implícita de leitura é encerrada ao fechar a sessão. O mecanismo para coordenar futuras operações de escrita e traduzir falhas de commit ainda deverá ser implementado; a fatia de health não demonstra esse fluxo.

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

O teste das migrations reais executa o histórico versionado sem gerar revisões. Sem revisões reais, ele comprova a configuração do Alembic, não a evolução de tabelas de negócio. Separadamente, o teste isolado de SQLModel gera uma revisão somente em diretório temporário para validar o template, upgrade e downgrade; essa revisão nunca entra no histórico da aplicação.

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

Ruff não substitui testes nem verificação estática de tipos. Um verificador de tipos não faz parte desta entrega.

## Decisões aceitas para a próxima entrega

A [issue #1](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1) especifica a autenticação básica para a demonstração acadêmica, implementada em `modules/identidade/`, com cadastro, login, identificação do usuário autenticado, renovação e logout sob `/api/auth`. O contrato de health permanece `GET /health`, inclusive após essa entrega. Os trade-offs estão nos ADRs de [JWTs stateless](adr/0001-autenticacao-jwt-stateless.md) e [cookies na mesma origem](adr/0002-autenticacao-exclusiva-por-cookies.md).

Rate limiting (incluindo SlowAPI, limites configuráveis e respostas `429`), preparação para produção e padronização global do prefixo `/api` ficam fora da #1. São assuntos adiados, sem requisitos de implementação nesta entrega. A revisão documental das decisões anteriores de stack e arquitetura é acompanhada na [issue #2](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/2), sem ampliar o escopo da autenticação.

## Limites e continuidade

Permanecem fora desta etapa: funcionalidades de negócio, autenticação, esquema completo, extensões antecipadas e `CONTRIBUTING.md`. As decisões de negócio pendentes continuam registradas no modelo lógico; esta base não as resolve implicitamente.

Na implementação inicial, as ferramentas do servidor de documentação externa não estavam disponíveis. Na adoção de SQLModel, consultamos essas ferramentas para verificar a [relação com SQLAlchemy/Pydantic](https://sqlmodel.tiangolo.com/features/), a [separação de modelos](https://sqlmodel.tiangolo.com/tutorial/fastapi/multiple-models/) e o [exemplo oficial de sessão async](https://github.com/fastapi/sqlmodel/blob/main/tests/test_asyncio.py). A compatibilidade também é validada localmente com PostgreSQL 18 via Testcontainers.
