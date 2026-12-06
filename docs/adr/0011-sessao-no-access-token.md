# Sessão no access token

> **Nota:** `get_session` passou a se chamar `get_sessao_atual`, e as rotas declaram o alias `SessaoAtual`, de `identidade/dependencies.py`. O `Usuario` da sessão passou a levar o perfil, e as rotas restritas a um perfil usam `SessaoCliente` ou `SessaoRecepcionista` ([ADR 0021](0021-perfil-na-sessao.md)). Depois, o perfil saiu do `Usuario`, e todas as rotas protegidas voltaram a usar `SessaoAtual` ([ADR 0025](0025-sem-perfil-na-sessao.md)). A decisão continua válida.

Substitui em parte o [ADR 0009](0009-usuario-autenticado-no-access-token.md). O access token é a **Sessão** do [glossário](../../GLOSSARY.md): carrega o `Usuario` completo (id em `sub`, mais nome, e-mail e datas de criação e atualização), e seus `iat` e `exp` são a emissão e a expiração da sessão. Continuamos *stateless* ([ADR 0001](0001-autenticacao-jwt-stateless.md)): o servidor não guarda sessões. O antigo `UsuarioAutenticado` era um terceiro formato parcial do usuário. A sessão separa quem é o usuário de por quanto tempo esse acesso vale, e reutiliza o mesmo `Usuario` do restante do módulo.

## Consequências e trade-offs

- `Sessao(usuario, emitida_em, expira_em)`, imutável, é o contrato de identidade para rotas protegidas de qualquer módulo, declarado como `Annotated[Sessao, Depends(get_session)]`.
- A sessão termina com o access. A renovação valida o refresh, consulta o banco e emite uma nova sessão com os dados atuais. O refresh é um mecanismo, não um termo do domínio.
- `/me` devolve a sessão inteira. Como os cookies são HttpOnly, é por ela que o frontend conhece `expira_em` e pode agendar a renovação.
- As datas do usuário passam a ser legíveis por quem obtiver o cookie, dentro da regra do ADR 0009: o payload só leva o que o próprio usuário pode ler. O token cresce alguns bytes.
- O logout apenas remove os cookies. Um access copiado continua válido até `expira_em`, o que já valia antes.
- Access tokens emitidos antes desta mudança não têm as claims de datas e passam a ser rejeitados. O impacto dura no máximo 5 minutos e é recuperável pela renovação.
