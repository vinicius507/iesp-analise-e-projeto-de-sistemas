# Aegir Hotel (Backend)

Backend para o projeto da disciplina de Análise e Projeto de Sistemas da
UNIESP.

Oferece um sistema para reservas e atendimento do Aegir Hotel. O escopo
planejado inclui catálogo de acomodações, reservas, pagamentos PIX e
atendimento com apoio de IA e transferência para recepcionistas.

## Stack

- Python 3.15 e FastAPI.
- Pydantic e Pydantic Settings para validação e configuração.
- PostgreSQL 18, SQLAlchemy 2, Psycopg 3 e Alembic para persistência e
  migrations em SQL puro.
- `uv` para dependências; Ruff, basedpyright, pytest e Testcontainers para
  qualidade e testes.
- Docker Compose para o banco de desenvolvimento.

## Por onde começar

- [Contribuição e execução local](CONTRIBUTING.md).
- [Receita para adicionar uma feature](docs/ADICIONAR-FEATURE.md).
- [Arquitetura: regras em vigor no código](docs/ARQUITETURA.md).
- [Glossário do domínio](GLOSSARY.md).
- [Documentação: requisitos, casos de uso e decisões](docs/README.md).
