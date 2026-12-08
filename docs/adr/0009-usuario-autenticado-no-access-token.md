# Usuário autenticado lido do access token

> **Nota:** a parte sobre `UsuarioAutenticado` e o conteúdo do access token foi substituída pelo [ADR 0011](0011-sessao-no-access-token.md). As decisões sobre consulta ao banco apenas na renovação, defasagem de até 5 minutos e legibilidade do payload continuam válidas. O cookie de access passou a valer para toda a API, com `Path=/api` ([ADR 0021](0021-perfil-na-sessao.md)). `NaoAutorizado` foi renomeado para `NaoAutenticado` pelo [ADR 0012](0012-tratamento-de-excecoes-declarado-nos-adaptadores.md). `get_session` passou a se chamar `get_sessao_atual`, e as rotas usam o alias `SessaoAtual`. A consulta ao banco apenas na renovação foi restringida pelo [ADR 0028](0028-exclusao-de-conta-encerra-o-acesso-e-mantem-a-identidade.md): as rotas que escrevem dados do usuário usam `SessaoAtiva`, que consulta o banco para recusar a conta excluída.

Complementa o [ADR 0001](0001-autenticacao-jwt-stateless.md). O access token passa a carregar, além das claims técnicas, `nome` e `email` do usuário, com `sub` sendo seu id. Rotas protegidas recebem o **Usuário autenticado** do [glossário](../../GLOSSARY.md) a partir desse token, sem consultar o banco, conforme a [especificação #16](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/16). Preferimos reduzir carga e latência por requisição a refletir imediatamente remoções ou alterações do usuário.

## Consequências e trade-offs

- `UsuarioAutenticado` (id, nome e e-mail, imutável) é o contrato público de identidade para rotas protegidas de qualquer módulo, declarado como `Annotated[UsuarioAutenticado, Depends(get_session)]`. A dependência conhece apenas cookies e tokens, e `/me` devolve exatamente esse objeto.
- O refresh token não leva dados do usuário. A renovação valida o refresh, consulta o banco e emite um novo par com nome e e-mail atuais; usuário inexistente resulta em "Autenticação inválida".
- Um usuário removido ou renomeado mantém acesso ou dados antigos por até 5 minutos, o prazo do access. Aceitamos essa defasagem; quem precisar do estado atual deve consultar o banco no próprio caso de uso.
- O JWT é assinado, não cifrado: nome e e-mail ficam legíveis por quem obtiver o cookie. O cookie é HttpOnly e os dados não aparecem ao JavaScript, mas não devem entrar no payload informações que não possam ser lidas pelo próprio usuário.
- Claims de usuário ausentes ou inválidas tornam o token inválido, como as demais falhas técnicas, e o autenticador as traduz para `NaoAutorizado`.
- Os cookies continuam restritos a `Path=/api/auth` ([ADR 0002](0002-autenticacao-exclusiva-por-cookies.md)). Rotas protegidas de outros módulos, fora desse caminho, só receberão o access do navegador depois que o caminho do cookie for revisto.
