# SQLModel sobre a infraestrutura assíncrona existente

> **Nota:** substituído pelo [ADR 0014](0014-migrations-em-sql-e-tabelas-geradas.md). O SQLModel saiu do projeto; o schema é definido por migrations em SQL e as classes de tabela são geradas por introspecção.

Adotamos SQLModel como API preferencial de modelos e consultas, preservando SQLAlchemy para engine, fábrica de sessões, exceções e integração com Alembic. A decisão, implementada na infraestrutura pelo commit [680d93b](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/commit/680d93b), não troca PostgreSQL/Psycopg nem unifica modelos persistidos com contratos HTTP: DTOs continuam separados para não expor automaticamente campos do banco.

## Trade-off e consequências

- A alternativa anterior era usar diretamente `DeclarativeBase` e a sessão do SQLAlchemy. A adoção de `SQLModel` e `AsyncSession.exec()` acrescenta uma API e sua dependência sem eliminar SQLAlchemy. Imports diretos continuam permitidos; wrappers apenas para escondê-los não são exigidos.
- A base e o metadata únicos preservam convenções de constraints e a integração com Alembic. Reverter a escolha após a criação de modelos e consultas exigirá revisar esses pontos e os tipos renderizados nas migrations, não apenas remover uma dependência.
- Migrations da aplicação permanecem explícitas, nunca no startup.

## Referências e limites

Consulte os [testes de infraestrutura](../../tests/test_database.py). A motivação original para preferir SQLModel permanece pendente de esclarecimento; não há comparação documentada de produtividade ou desempenho que sustente essa preferência.
