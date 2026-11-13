# Adicionar uma feature

Use esta receita para criar um módulo novo ou mudar um existente (rota ou
tabela nova). Passos marcados com **(só em módulo novo)** você pula se o módulo
já existe. Os exemplos vêm de **Health**, o módulo mais simples, e de
**Identidade**, o único com regras de domínio; copie a forma, não o conteúdo.

Antes de começar: [setup feito](../CONTRIBUTING.md#setup-e-execução) e uma
branch criada para a issue.

## Forma do módulo

| Arquivo | Papel | Quando criar | Exemplo |
| --- | --- | --- | --- |
| `router.py` | Rotas HTTP, `router` e `TAGS` | Sempre | [Health](../src/aegir_hotel/modules/health/router.py) |
| `service.py` | Casos de uso centrais | Sempre que houver regra ou orquestração | [Identidade](../src/aegir_hotel/modules/identidade/service.py) |
| `repository.py` | Acesso ao banco | Quando o módulo lê ou grava dados | [Identidade](../src/aegir_hotel/modules/identidade/repository.py) |
| `domain.py` | Objetos de domínio | Quando há dados do domínio | [Identidade](../src/aegir_hotel/modules/identidade/domain.py) |
| `errors.py` | Exceções de domínio | Quando algo pode falhar por regra | [Identidade](../src/aegir_hotel/modules/identidade/errors.py) |
| `schemas.py` | Entrada e saída que não são domínio | Quando a rota recebe corpo | [Identidade](../src/aegir_hotel/modules/identidade/schemas.py) |

## Passos

0. **Entender a feature.** Leia o RF em [requisitos](01-REQUISITOS.md), o caso
   de uso em [casos de uso](02-CASOS-DE-USO.md) e os termos no
   [glossário](../GLOSSARY.md).

1. **Glossário.** Acrescente ao [`GLOSSARY.md`](../GLOSSARY.md) todo termo novo
   que vai virar nome no código. Ex.: “Sessão”.

2. **Migration de schema** — só se a tabela ainda não existe: confira antes a
   [0001_init](../migrations/versions/0001_init.up.sql), que já cria reservas e
   pagamentos, entre outras. Crie em `migrations/versions/NNNN_<nome>`.
   [Como](../CONTRIBUTING.md#migrations-e-tabelas). [Regra](ARQUITETURA.md#persistência).
   ```sh
   # Confira: aplica, desfaz e reaplica sem erro.
   make migrate && make downgrade revision=-1 && make migrate
   ```

3. **Migration de dados** — só se o módulo tem dado de referência que vem
   pronto: `INSERT` no up e `DELETE` no down, em uma revisão própria.

4. **Gerar as tabelas** — só se o schema mudou.
   ```sh
   # Confira: a classe da tabela nova aparece em src/aegir_hotel/core/tables.py.
   make schema
   ```

5. **`domain.py`.** Objetos de domínio do módulo, como `<Conceito>`, ex.:
   `Usuario`. Ex.: [domain.py](../src/aegir_hotel/modules/identidade/domain.py).
   Regra: [ARQUITETURA](ARQUITETURA.md#http-e-openapi).

6. **`errors.py`.** Uma exceção por falha de regra, como `<Conceito><Falha>`, ex.:
   `EmailJaCadastrado`.
   Ex.: [errors.py](../src/aegir_hotel/modules/identidade/errors.py).
   Regra: [ARQUITETURA](ARQUITETURA.md#erros).

7. **`schemas.py`** — só se a rota recebe corpo. Ex.:
   [schemas.py](../src/aegir_hotel/modules/identidade/schemas.py). Regra:
   [ARQUITETURA](ARQUITETURA.md#http-e-openapi).

8. **`repository.py`.** Consultas às tabelas do módulo, em `<Tabela>Repository`,
   ex.: `UsuariosRepository`. Ex.: [repository.py](../src/aegir_hotel/modules/identidade/repository.py).
   Regra: [ARQUITETURA](ARQUITETURA.md#persistência).

9. **`service.py`.** Os casos de uso centrais do módulo, em `<Módulo>Service`,
   ex.: `IdentidadeService`. Um processo com nome próprio no glossário pode ter
   seu `<Termo>Service` no arquivo do termo, junto com seus mecanismos, ex.:
   `RecuperacaoSenhaService` em [recuperacoes.py](../src/aegir_hotel/modules/identidade/recuperacoes.py).
   Ex.: [service.py](../src/aegir_hotel/modules/identidade/service.py).
   Regra: [ARQUITETURA](ARQUITETURA.md#composição-fronteiras-e-transações).

10. **`router.py`.** As rotas, com `router` e `TAGS`. Ex.:
    [router.py](../src/aegir_hotel/modules/health/router.py).
    Regra: [ARQUITETURA](ARQUITETURA.md#http-e-openapi).

11. **`app.py`** **(só em módulo novo).** Inclua o router e as `TAGS` do módulo
    em [`app.py`](../src/aegir_hotel/app.py).
    ```sh
    # Confira: a rota aparece em http://localhost:8000/api/docs.
    make dev
    ```

12. **Testes.** Em `tests/<módulo>/test_api.py` **(pasta só em módulo novo)**: um
    teste por rota no caso feliz e um por `@handles_exception`, sem mocks; unitário só
    para regra própria. Ex.: [test_api.py](../tests/health/test_api.py). [Como rodar](../CONTRIBUTING.md#verificações).

13. **Verificar.**
    ```sh
    # Confira: os dois passam.
    make check && make test
    ```

14. **Abrir o PR** vinculando a issue e preenchendo o
    [checklist do modelo](../.github/pull_request_template.md), como no
    [fluxo de contribuição](../CONTRIBUTING.md#fluxo-de-contribuição).
