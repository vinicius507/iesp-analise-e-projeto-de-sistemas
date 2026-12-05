# Autenticação exclusiva por cookies na mesma origem

> **Nota:** a padronização global do prefixo `/api`, adiada abaixo, foi decidida no [ADR 0020](0020-prefixo-global-api.md): health e a documentação OpenAPI também ficam sob `/api`. O cookie de access passou a valer para toda a API, com `Path=/api`, e o de refresh continua restrito a `Path=/api/auth` ([ADR 0021](0021-perfil-na-sessao.md)).

Frontend e API compartilham a origem, com as novas rotas de autenticação sob `/api/auth`. A padronização global do prefixo `/api`, incluindo health, fica para outra issue e não faz parte da #1. Usamos JWTs exclusivamente em cookies HttpOnly e dependências pequenas de autenticação por cookie, em vez de adaptar OAuth2PasswordBearer, que extrai tokens do header Authorization. Essa decisão substitui explicitamente o requisito inicial de OAuth2 Password Bearer e evita expor tokens ao JavaScript ou manter dois transportes. Decisão aceita na [especificação de autenticação (#1)](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1), ainda pendente de implementação.

## Consequências

- Cookies sem Domain, com SameSite=Lax e Secure em produção; exceção explícita para HTTP local. O access vale para `Path=/api`, para chegar às rotas protegidas de qualquer módulo, e o refresh fica restrito a `Path=/api/auth`, onde é usado. Tokens não aparecem nos corpos das respostas nem em localStorage.
- Operações com corpo aceitam somente JSON. GET não altera estado e não há CORS permissivo.
- A autenticação não deve anunciar Bearer no OpenAPI nem aceitar Authorization como alternativa.
- Clientes não navegador precisam obedecer ao contrato de cookies. Publicação cross-origin ou suporte a Bearer exigirão revisão do contrato.
- A entrega acadêmica exige apenas instruções para execução local na mesma origem, sem roteiro de publicação ou preparação para operação em produção.
