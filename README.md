# Aegir Hotel — Backend

Projeto acadêmico de análise e projeto de sistemas para reservas e atendimento
do Aegir Hotel. O escopo planejado inclui catálogo de acomodações, reservas,
pagamentos PIX e atendimento com apoio de IA e transferência para recepcionistas.

O backend implementa a infraestrutura e a autenticação básica; as demais
capacidades estão descritas nos requisitos e modelos, ainda não implementadas.

## Stack

- Python 3.15 e FastAPI.
- Pydantic e Pydantic Settings para validação e configuração.
- PostgreSQL 18, SQLModel, Psycopg 3 e Alembic para persistência e migrations.
- `uv` para dependências; Ruff, pytest e Testcontainers para qualidade e testes.
- Docker Compose para o banco de desenvolvimento.

## Por onde começar

- [Contribuição e execução local](CONTRIBUTING.md).
- [Documentação: requisitos, modelos e decisões](docs/README.md).
- [Arquitetura do backend](docs/04-ARQUITETURA-BACKEND.md).
- [Glossário do domínio](GLOSSARY.md).
