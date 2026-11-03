# Adicionar uma feature

Use esta receita para criar um módulo novo ou mudar um existente (rota ou
tabela nova). Passos marcados com **(só em módulo novo)** você pula se o módulo
já existe. O exemplo em todos os passos é o módulo **Catálogo** (RF-001).

Antes de começar: [setup feito](../CONTRIBUTING.md#setup-e-execução) e uma
branch criada para a issue.

## Forma do módulo

| Arquivo | Papel | Quando criar | Exemplo no Catálogo |
| --- | --- | --- | --- |
| `router.py` | Rotas HTTP, `router` e `TAGS` | Sempre | [router.py](../src/aegir_hotel/modules/catalogo/router.py) |
| `service.py` | Caso de uso | Sempre que houver regra ou orquestração | [service.py](../src/aegir_hotel/modules/catalogo/service.py) |
| `repository.py` | Acesso ao banco | Quando o módulo lê ou grava dados | [repository.py](../src/aegir_hotel/modules/catalogo/repository.py) |
| `domain.py` | Objetos de domínio | Quando há dados do domínio | [domain.py](../src/aegir_hotel/modules/catalogo/domain.py) |
| `errors.py` | Exceções de domínio | Quando algo pode falhar por regra | [errors.py](../src/aegir_hotel/modules/catalogo/errors.py) |
| `schemas.py` | Entrada e saída que não são domínio | Quando a rota recebe corpo | O Catálogo não tem: só leitura |

## Passos

0. **Entender a feature.** Leia o RF em [requisitos](01-REQUISITOS.md), o caso
   de uso em [casos de uso](02-CASOS-DE-USO.md) e os termos no
   [glossário](../GLOSSARY.md).

1. **Glossário.** Acrescente ao [`GLOSSARY.md`](../GLOSSARY.md) todo termo novo
   que vai virar nome no código. Ex.: “Catálogo”.

2. **Migration de schema.** Crie as tabelas em `migrations/versions/NNNN_<nome>`,
   como em [0002_catalogo](../migrations/versions/0002_catalogo.up.sql).
   [Como](../CONTRIBUTING.md#migrations-e-tabelas). [Regra](ARQUITETURA.md#persistência).
   ```sh
   # Confira: aplica, desfaz e reaplica sem erro.
   make migrate && make downgrade revision=-1 && make migrate
   ```

3. **Migration de dados** — só se o módulo tem dado de referência que vem
   pronto. Ex.: [0003_catalogo_inicial](../migrations/versions/0003_catalogo_inicial.up.sql).
   Regra: [ADR 0016](adr/0016-dados-de-referencia-em-migrations-de-dados.md).

4. **Gerar as tabelas.**
   ```sh
   # Confira: a classe da tabela nova aparece em src/aegir_hotel/core/tables.py.
   make schema
   ```

5. **`domain.py`.** Objetos de domínio do módulo, como `<Conceito>`, ex.:
   `TipoAcomodacao`. Ex.: [domain.py](../src/aegir_hotel/modules/catalogo/domain.py).
   Regra: [ARQUITETURA](ARQUITETURA.md#http-e-openapi).

6. **`errors.py`.** Uma exceção por falha de regra, como `<Conceito><Falha>`, ex.:
   `TipoAcomodacaoNaoEncontrado`. Ex.: [errors.py](../src/aegir_hotel/modules/catalogo/errors.py).
   Regra: [ARQUITETURA](ARQUITETURA.md#erros).

7. **`schemas.py`** — só se a rota recebe corpo. Regra:
   [ARQUITETURA](ARQUITETURA.md#http-e-openapi).

8. **`repository.py`.** Consultas às tabelas do módulo, em `<Tabela>Repository`,
   ex.: `TiposAcomodacaoRepository`. Ex.: [repository.py](../src/aegir_hotel/modules/catalogo/repository.py).
   Regra: [ARQUITETURA](ARQUITETURA.md#persistência).

9. **`service.py`.** O caso de uso, em `<Módulo>Service`, ex.: `CatalogoService`.
   Ex.: [service.py](../src/aegir_hotel/modules/catalogo/service.py).
   Regra: [ARQUITETURA](ARQUITETURA.md#composição-fronteiras-e-transações).

10. **`router.py`.** As rotas, com `router` e `TAGS`. Ex.:
    [router.py](../src/aegir_hotel/modules/catalogo/router.py).
    Regra: [ARQUITETURA](ARQUITETURA.md#http-e-openapi).

11. **`app.py`** **(só em módulo novo).** Inclua o router e as `TAGS` do módulo
    em [`app.py`](../src/aegir_hotel/app.py).
    ```sh
    # Confira: a rota aparece em http://localhost:8000/docs.
    make dev
    ```

12. **Testes.** Em `tests/<módulo>/test_api.py` **(pasta só em módulo novo)**: um
    teste por rota no caso feliz e um por `@handles_exception`, sem mocks; unitário só
    para regra própria. Ex.: [test_api.py](../tests/catalogo/test_api.py). [Como rodar](../CONTRIBUTING.md#verificações).

13. **Verificar.**
    ```sh
    # Confira: os dois passam.
    make check && make test
    ```

14. **Abrir o PR** vinculando a issue e preenchendo o
    [checklist do modelo](../.github/pull_request_template.md), como no
    [fluxo de contribuição](../CONTRIBUTING.md#fluxo-de-contribuição).
