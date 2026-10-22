# SQLModel sobre a infraestrutura assíncrona existente

Adotamos SQLModel como API preferencial de modelos e consultas, preservando SQLAlchemy para engine, fábrica de sessões, exceções e integração com Alembic. A decisão, implementada na infraestrutura pelo commit [680d93b](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/commit/680d93b), não troca PostgreSQL/Psycopg nem unifica modelos persistidos com contratos HTTP: DTOs continuam separados para não expor automaticamente campos do banco.

## Trade-off e consequências

- A alternativa anterior, comprovada pelo diff, era usar diretamente `DeclarativeBase` e a sessão do SQLAlchemy. A adoção de `SQLModel` e `AsyncSession.exec()` acrescenta uma API e sua dependência sem eliminar SQLAlchemy. Imports diretos continuam permitidos; wrappers apenas para escondê-los não são exigidos.
- A base e o metadata únicos preservam convenções de constraints e a integração com Alembic. Reverter a escolha após a criação de modelos e consultas exigirá revisar esses pontos e os tipos renderizados nas migrations, não apenas remover uma dependência.
- A infraestrutura assíncrona já está implementada. O commit de adoção não criou tabelas de negócio: os testes de mapeamento, persistência e autogenerate usam um modelo isolado e revisões temporárias. Migrations da aplicação permanecem explícitas, nunca no startup.

## Evidências e limite da retrospectiva

A [arquitetura](../04-ARQUITETURA-BACKEND.md#persistência-com-sqlmodel), o diff de 680d93b e [os testes de infraestrutura](../../tests/test_database.py) sustentam a mudança e suas consequências. O histórico consultado não registra uma comparação de produtividade ou desempenho que explique por que SQLModel foi preferido naquele momento; essa motivação fica pendente de esclarecimento pelo mantenedor, não é reconstruída como fato.

Também não há comparação documentada que justifique retrospectivamente a escolha original de FastAPI, PostgreSQL ou async em vez de sync. A stack permanece descrita na arquitetura, sem atribuir a esta decisão garantias de desempenho ou adequação à produção.
