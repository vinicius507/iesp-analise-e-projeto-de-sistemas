# Sem perfil na sessão

Substitui o [ADR 0021](0021-perfil-na-sessao.md). O recepcionista saiu dos requisitos (RF-013, RF-014): todo usuário é **Cliente**, conforme o [glossário](../../GLOSSARY.md). Por isso, removemos o enum `Perfil`, o campo `Usuario.perfil` e a coluna `usuarios.perfil`. O access token não carrega mais a claim `perfil`, e as rotas protegidas declaram só `SessaoAtual` ([ADR 0011](0011-sessao-no-access-token.md)). A reserva perdeu os status `CHECK_IN_REALIZADO` e `CHECK_OUT_REALIZADO`, que só a recepção registrava: restam `PENDENTE`, `CONFIRMADA` e `CANCELADA`.

## Consequências

- `SessaoCliente`, `SessaoRecepcionista` e `AcessoNegado` deixam de existir. Nenhuma rota responde `403` por perfil. O único `403` é a senha atual incorreta, na troca de senha ([ADR 0026](0026-alteracoes-da-conta-mantem-a-sessao-de-quem-alterou.md)) e na alteração de e-mail ([ADR 0027](0027-alteracao-de-email-confirmada-pelo-novo-endereco.md)).
- Um access token emitido antes da mudança ainda traz a claim `perfil`. A validação ignora claims que não conhece, e o token continua válido até expirar, em no máximo 5 minutos. A sessão lida dele não tem perfil.
- A migration apaga os usuários com perfil `RECEPCIONISTA` e falha se algum tiver reserva ou evento de auditoria, ou se existir reserva ou evento com os status removidos. O downgrade recria o perfil e os status, mas não os recepcionistas apagados.
- A decisão do ADR 0021 sobre os cookies continua valendo: o access vale para `Path=/api`, para chegar às rotas protegidas de qualquer módulo, e o refresh continua restrito a `Path=/api/auth` ([ADR 0002](0002-autenticacao-exclusiva-por-cookies.md)).
