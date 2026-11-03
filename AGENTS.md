# Aegir Hotel

Backend acadêmico em Python/FastAPI para reservas e atendimento do Aegir Hotel.

Use português brasileiro nas interações, na documentação e nos títulos e
descrições de issues. No código, use inglês e reserve o português para termos de
domínio e textos user-facing, conforme a regra de
[idioma](docs/ARQUITETURA.md#idioma).

Gerencie dependências com `uv`: `uv sync --locked` e `uv run --locked <comando>`.
`make check` verifica lint, formatação e tipos de `src/`, não testes. Consulte as
[verificações](CONTRIBUTING.md#verificações).

## Consulte conforme a tarefa

- Executar o projeto: [guia de contribuição](CONTRIBUTING.md#setup-e-execução).
- Adicionar uma feature: [receita](docs/ADICIONAR-FEATURE.md).
- Alterar código existente ou arquitetura: [arquitetura](docs/ARQUITETURA.md) e
  [glossário](GLOSSARY.md); [ADRs](docs/adr/) quando precisar do porquê.
- Consultar requisitos e casos de uso: [índice da documentação](docs/README.md).

## Agent skills

- Issues e especificações de trabalho: GitHub via `gh`, conforme o
  [rastreador](docs/agents/issue-tracker.md).
- Triagem e publicação de especificações ou tickets: use o
  [mapeamento de labels](docs/agents/triage-labels.md).
- Exploração de código e modelagem: siga as
  [regras de domínio](docs/agents/domain.md); contexto único com
  `GLOSSARY.md` na raiz, regras vigentes em `docs/ARQUITETURA.md` e ADRs em
  `docs/adr/`.
