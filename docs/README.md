# Documentação

## Produto e modelo futuro

- [Requisitos](01-REQUISITOS.md)
- [Casos de uso](02-CASOS-DE-USO.md)
- [Modelo lógico](03-MODELO-LOGICO.md) e [diagramas](diagramas/)
- [Glossário do domínio](../GLOSSARY.md)

## Arquitetura e decisões

- [Base implementada do backend](04-ARQUITETURA-BACKEND.md)
- [ADR 0001 — JWTs sem estado de sessões](adr/0001-autenticacao-jwt-stateless.md)
- [ADR 0002 — Autenticação exclusiva por cookies](adr/0002-autenticacao-exclusiva-por-cookies.md)

- [ADR 0003 — SQLModel na persistência assíncrona](adr/0003-sqlmodel-na-persistencia-assincrona.md)
- [ADR 0004 — Composição por dependências de classe](adr/0004-composicao-por-dependencias-de-classe.md)
- [ADR 0005 — Fronteiras modulares e transações](adr/0005-fronteiras-modulares-e-transacoes.md)
- [ADR 0006 — Fronteiras de domínio, segurança e HTTP](adr/0006-fronteiras-de-dominio-seguranca-e-http.md)

ADRs registram decisões e seus motivos; não comprovam implementação. A especificação e o acompanhamento da autenticação ficam na [issue #1](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1). A revisão retrospectiva da stack e da arquitetura está registrada na [issue #2](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/2), sem inventar justificativas históricas.

## Convenções para agentes

- [Rastreador de issues](agents/issue-tracker.md)
- [Labels de triagem](agents/triage-labels.md)
- [Documentação de domínio](agents/domain.md)
