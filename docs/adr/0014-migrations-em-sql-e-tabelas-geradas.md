# Migrations em SQL puro e tabelas geradas por introspecção

Substitui o [ADR 0003](0003-sqlmodel-na-persistencia-assincrona.md). O schema é definido **somente** por migrations escritas em SQL e versionadas pelo Alembic: cada revisão é um wrapper fino (`NNNN_nome.py`) que executa os arquivos irmãos `NNNN_nome.up.sql` e `NNNN_nome.down.sql`. A tipagem das consultas vem de classes de tabela geradas pelo `sqlacodegen` a partir de um banco migrado, num único arquivo compartilhado (`core/tables.py`) que nunca é editado à mão. Os repositories consultam essas classes com SQLAlchemy 2 puro e convertem os resultados para os objetos de domínio com `model_validate(..., from_attributes=True)`. O SQLModel saiu do projeto. Decidido na [#31](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/31): com o autogenerate, o schema era consequência das entidades Python, índices funcionais, defaults e constraints passavam pela API de modelos, e entidade, migration e objeto de domínio descreviam os mesmos dados em três lugares.

## Consequências

- O SQL do PostgreSQL é a única fonte do schema, inclusive dos defaults: `id` usa `uuidv7()` e os instantes de criação e atualização usam `now()`. A engine fixa o fuso da sessão em UTC, e o repository define `atualizado_em = now()` em todo `UPDATE`; não há trigger.
- O arquivo gerado contém apenas classes com colunas `Mapped[T]`, sem relationships, índices nem constraints, e exclui `alembic_version`. O metadata não gera DDL, por isso não tem `naming_convention`. Os testes regeneram o arquivo a partir do `head` e falham se ele divergir do commitado; a versão do `sqlacodegen` é fixada para que uma atualização não altere a saída sem aviso.
- `select(...)` sobre as classes geradas é tipado (`Select[UUID, str]`), mas `row.atributo` em `Row` é `Any`: o SQLAlchemy só tipa `Row` posicionalmente e o Python não tem *mapped types*. A correspondência entre tabela e domínio é verificada pelo pydantic em tempo de execução. Por isso, nos repositories, o padrão é `select(Tabela)` + `scalars()` e validar para o domínio; projeções pequenas e agregações são desempacotadas como tupla; projeção validada direto para o domínio fica para quando trazer a linha inteira for caro de verdade.
- `op.execute` passa o SQL por `text()`: `:palavra` dentro de literais seria tratado como parâmetro (`::tipo` não é afetado). Comandos que não rodam em transação, como `CREATE INDEX CONCURRENTLY`, usam `op.get_context().autocommit_block()` na revisão. O modo offline (`--sql`) continua funcionando, pois o SQL chega ao Alembic como texto.
- O downgrade é obrigatório e os testes executam upgrade, downgrade até a base e upgrade de novo.
- A migration `init` pode ser reescrita enquanto não existir banco que não possa ser recriado (`make db-reset`); depois disso, congela.

## Alternativas descartadas

Outra ferramenta de versionamento (dbmate, sqitch), geração de consultas a partir de SQL (sqlc), troca de ORM (Piccolo, Prisma), um schema ou arquivo de tabelas por módulo e um gerador próprio sobre `MetaData.reflect()`, mantido como plano B caso o `sqlacodegen` mapeie mal algum tipo.
