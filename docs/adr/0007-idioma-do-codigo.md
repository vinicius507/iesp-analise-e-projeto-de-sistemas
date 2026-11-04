# Idioma do código: português restrito ao domínio e ao usuário

> **Nota:** a lista de arquivos de módulo foi substituída pelo [ADR 0015](0015-idioma-dos-nomes-de-pastas-e-arquivos.md), que define o idioma dos nomes de pastas e arquivos, e pela [receita](../ADICIONAR-FEATURE.md), que define a forma do módulo. Os demais pontos continuam válidos.

Escrevemos o código em inglês e reservamos o português para os termos de domínio e para os textos lidos pelo consumidor da API. A regra vale para `src/`, `tests/` e `migrations/`; documentação, ADRs, glossário, commits e issues permanecem em português.

## Regra

- **Termos de domínio** são os do [glossário](../../GLOSSARY.md) e as operações dos [casos de uso](../02-CASOS-DE-USO.md). Formam a raiz dos identificadores nos arquivos de domínio de `modules/<módulo>/` (`domain`, `errors`, `repository`, `service`, `schema`, `senhas`): entidades, atributos, exceções e métodos de services e repositories. Sufixos técnicos ficam em inglês, como em `UsuariosRepository` e `IdentidadeService`.
- **Adaptadores** de `modules/` (`router`, `dependencies`, `cookies`), **mecanismos técnicos** de `modules/` (`tokens`) e **infraestrutura** (`core/`, `http/`) ficam em inglês; apenas referenciam tipos de domínio.
- **Variáveis locais e helpers** ficam em inglês, exceto quando nomeiam um conceito de domínio, como `usuario_id`.
- **Textos user-facing** ficam em português: corpo das respostas HTTP (mensagens de `DomainError`, validação, health) e documentação OpenAPI (tags, descrições e nomes de rotas).
- Docstrings, comentários, mensagens de exceções internas e erros de configuração ficam em inglês.
- Nomes de testes seguem a mesma regra: estrutura em inglês e termos de domínio como aparecem no código, como em `test_cadastro_rejects_senha_out_of_bounds`.
- O schema do banco espelha os atributos das entidades e, portanto, usa os termos de domínio.

## Consequências e trade-offs

O código fica bilíngue, mas de forma previsível: um nome em português sinaliza um conceito do domínio, verificável no glossário. Traduzir tudo para inglês afastaria o código da linguagem dos requisitos; manter tudo em português forçaria traduções de termos técnicos e destoaria das bibliotecas. Termos novos de domínio exigem entrada no glossário antes de aparecerem em português no código. Paths HTTP e chaves JSON são contrato e não mudam por esta regra.
