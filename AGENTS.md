# Aegir Hotel

Backend acadêmico em Python/FastAPI para reservas e atendimento do Aegir Hotel.

Use português brasileiro nas interações, na documentação e nos títulos e
descrições de issues. No código, use inglês e reserve o português para termos de
domínio e textos user-facing, conforme o [ADR 0007](docs/adr/0007-idioma-do-codigo.md).

Gerencie dependências com `uv`: `uv sync --locked` e `uv run --locked <comando>`.
`make check` verifica lint e formatação, não testes ou tipos. O typecheck é
opcional, exige `basedpyright` instalado e cobre o recorte indicado em
[verificações](CONTRIBUTING.md#verificações).

## Consulte conforme a tarefa

- Executar o projeto: [guia de contribuição](CONTRIBUTING.md#setup-e-execução).
- Alterar o backend: [ADRs](docs/adr/) e [glossário](GLOSSARY.md).
- Consultar requisitos e casos de uso: [índice da documentação](docs/README.md).

## Agent skills

- Issues e especificações de trabalho: GitHub via `gh`, conforme o
  [rastreador](docs/agents/issue-tracker.md).
- Triagem e publicação de especificações ou tickets: use o
  [mapeamento de labels](docs/agents/triage-labels.md).
- Exploração de código e modelagem: siga as
  [regras de domínio](docs/agents/domain.md); contexto único com
  `GLOSSARY.md` na raiz e ADRs em `docs/adr/`.
