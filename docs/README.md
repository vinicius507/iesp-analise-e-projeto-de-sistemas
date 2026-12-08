# Documentação

Para preparar o ambiente e contribuir, consulte o [guia de contribuição](../CONTRIBUTING.md).

## Arquitetura e operação

- [Receita para adicionar uma feature](ADICIONAR-FEATURE.md)
- [Arquitetura: regras em vigor no código](ARQUITETURA.md)
- [Worktrees com worktrunk (opcional)](WORKTREES.md)

## Produto

- [Requisitos](01-REQUISITOS.md)
- [Casos de uso](02-CASOS-DE-USO.md)
- [Diagramas](diagramas/), incluindo o [modelo lógico](diagramas/03-modelo-logico.mmd)
  e o [ciclo de vida da reserva](diagramas/04-maquina-estados-reserva.mmd)
- [Glossário do domínio](../GLOSSARY.md)

## Decisões

ADR aceito não é editado, exceto pela nota de substituição: mudar uma decisão é escrever um novo ADR e acrescentar a nota no substituído. As regras em vigor estão em [`ARQUITETURA.md`](ARQUITETURA.md).

- [ADR 0001 — JWTs sem estado de sessões](adr/0001-autenticacao-jwt-stateless.md) (restringido em parte pelo 0018)
- [ADR 0002 — Autenticação exclusiva por cookies](adr/0002-autenticacao-exclusiva-por-cookies.md)
- [ADR 0003 — SQLModel na persistência assíncrona](adr/0003-sqlmodel-na-persistencia-assincrona.md) (substituído pelo 0014)
- [ADR 0004 — Composição por dependências de classe](adr/0004-composicao-por-dependencias-de-classe.md)
- [ADR 0005 — Fronteiras modulares e transações](adr/0005-fronteiras-modulares-e-transacoes.md)
- [ADR 0006 — Fronteiras de domínio, segurança e HTTP](adr/0006-fronteiras-de-dominio-seguranca-e-http.md) (substituído em parte pelos 0008, 0009, 0012 e 0013)
- [ADR 0007 — Idioma do código](adr/0007-idioma-do-codigo.md) (substituído em parte pelo 0015)
- [ADR 0008 — Mecanismos de autenticação na identidade](adr/0008-mecanismos-de-autenticacao-na-identidade.md) (substituído em parte pelo 0013)
- [ADR 0009 — Usuário autenticado no access token](adr/0009-usuario-autenticado-no-access-token.md) (substituído em parte pelo 0011, restringido em parte pelo 0028)
- [ADR 0010 — Objetos de domínio como saída HTTP](adr/0010-objetos-de-dominio-como-saida-http.md)
- [ADR 0011 — Sessão no access token](adr/0011-sessao-no-access-token.md)
- [ADR 0012 — Tratamento de exceções declarado nos adaptadores](adr/0012-tratamento-de-excecoes-declarado-nos-adaptadores.md)
- [ADR 0013 — Estado da aplicação no processo](adr/0013-estado-da-aplicacao-no-processo.md)
- [ADR 0014 — Migrations em SQL puro e tabelas geradas](adr/0014-migrations-em-sql-e-tabelas-geradas.md)
- [ADR 0015 — Idioma dos nomes de pastas e arquivos](adr/0015-idioma-dos-nomes-de-pastas-e-arquivos.md)
- [ADR 0017 — Auditoria de reserva por trigger](adr/0017-auditoria-de-reserva-por-trigger.md)
- [ADR 0018 — Redefinição de senha recusa o refresh anterior](adr/0018-redefinicao-de-senha-recusa-refresh-anterior.md)
- [ADR 0019 — Envio de e-mail sem garantia de entrega](adr/0019-envio-de-email-sem-garantia-de-entrega.md)
- [ADR 0021 — Perfil na sessão](adr/0021-perfil-na-sessao.md) (substituído pelo 0025)
- [ADR 0022 — Leitura do catálogo por serviço público](adr/0022-leitura-do-catalogo-por-servico-publico.md)
- [ADR 0023 — Imagens da aparência em corpo binário](adr/0023-imagens-da-aparencia-em-corpo-binario.md)
- [ADR 0024 — Pagamento PIX simulado em módulo próprio](adr/0024-pagamento-pix-simulado-em-modulo-proprio.md)
- [ADR 0025 — Sem perfil na sessão](adr/0025-sem-perfil-na-sessao.md)
- [ADR 0026 — Alterações da conta mantêm a sessão de quem alterou](adr/0026-alteracoes-da-conta-mantem-a-sessao-de-quem-alterou.md)
- [ADR 0027 — Alteração de e-mail confirmada pelo novo e-mail](adr/0027-alteracao-de-email-confirmada-pelo-novo-email.md)
- [ADR 0028 — Exclusão de conta encerra o acesso e mantém a identidade do hóspede](adr/0028-exclusao-de-conta-encerra-o-acesso-e-mantem-a-identidade.md)

Requisitos, casos de uso e modelo lógico descrevem o produto planejado; o schema em vigor está nas [migrations](../migrations/versions/). ADRs registram decisões e consequências. Especificações e acompanhamento de tarefas ficam nas [issues](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues).

## Convenções para agentes

- [Rastreador de issues](agents/issue-tracker.md)
- [Labels de triagem](agents/triage-labels.md)
- [Documentação de domínio](agents/domain.md)
