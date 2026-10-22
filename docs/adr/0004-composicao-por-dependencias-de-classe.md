# Composição automática por dependências de classe

Aceitamos construtores de services e repositories acoplados ao `Depends` do FastAPI em troca da composição automática da árvore `Route → Service → Repository → DatabaseSession`. Cada camada declara suas dependências, em vez de a rota construir a árvore manualmente ou repassar configuração e sessão às camadas internas.

## Consequências

- A composição fica próxima de quem consome a dependência, mas as classes de aplicação passam a conhecer FastAPI. Remover esse mecanismo quando houver várias fatias exigirá rever construtores, composição e overrides de testes.
- Instanciação direta com dependências explícitas continua possível em testes; não se introduz um contêiner de injeção ou interfaces abstratas para ocultar esse acoplamento.
- O ciclo de vida da sessão permanece na dependência geradora com `yield`. Composição automática não implica commit automático nem transfere à rota a coordenação transacional.

## Evidências e estado

O trade-off já está explícito na [arquitetura](../04-ARQUITETURA-BACKEND.md#organização-e-dependências). A fatia implementada de health demonstra a escolha em [service.py](../../src/aegir_hotel/modules/health/service.py), [repository.py](../../src/aegir_hotel/modules/health/repository.py) e nos [testes de contrato e overrides](../../tests/test_health.py). Não há evidência de avaliação histórica de contêineres alternativos; este registro não afirma que ocorreu.
