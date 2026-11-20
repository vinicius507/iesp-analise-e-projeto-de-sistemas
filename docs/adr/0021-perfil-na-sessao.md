# Perfil na sessão

Complementa o [ADR 0011](0011-sessao-no-access-token.md). O **Perfil** do [glossário](../../GLOSSARY.md) passa a ser atributo de `Usuario`, um enum `Perfil` com `CLIENTE` e `RECEPCIONISTA`, e por isso entra no access token junto com os demais dados do usuário. Rotas restritas a um perfil leem o perfil da sessão, sem consultar o banco. Preferimos manter o padrão dos ADRs [0001](0001-autenticacao-jwt-stateless.md) e [0009](0009-usuario-autenticado-no-access-token.md), que evita uma consulta ao banco por requisição, a fazer o rebaixamento de um recepcionista valer na hora.

## Consequências

- `identidade/dependencies.py` expõe `SessaoCliente` e `SessaoRecepcionista` ao lado de `SessaoAtual`. As duas partem de `get_sessao_atual`, devolvem a mesma `Sessao` quando o perfil confere e, caso contrário, levantam `AcessoNegado`, traduzido para 403.
- `SessaoAtual` fica para as rotas que valem para qualquer perfil, como `/me`. Como um perfil não acumula as ações de outro, as rotas exclusivas de Cliente também checam o perfil: um recepcionista não solicita reservas para si mesmo. A dependência de cada rota é decidida junto com o seu caso de uso.
- Um usuário rebaixado mantém as ações do perfil anterior por até 5 minutos, o prazo do access. Um caso de uso que precise do perfil atual deve consultar o banco por conta própria.
- `perfil` é uma claim obrigatória do access token. Um token sem ela é inválido; não existe perfil assumido por padrão.
- O cadastro público sempre cria Clientes. Recepcionistas são criados fora da API, e não há caso de uso para trocar o perfil de um usuário.
- Rotas de outros módulos ainda não recebem o cookie de access, que continua restrito a `Path=/api/auth` ([ADR 0002](0002-autenticacao-exclusiva-por-cookies.md)). Esse caminho precisa ser revisto antes da primeira rota protegida por perfil fora da identidade.

## Alternativas descartadas

Consultar o perfil no banco a cada ação restrita faria o rebaixamento valer na hora, mas custaria uma consulta por requisição e criaria uma exceção ao modelo *stateless*. Uma fábrica genérica `exige_perfil(...)` só compensaria se perfis pudessem se combinar. Com dois perfis exclusivos, aliases nomeados deixam a rota mais legível.