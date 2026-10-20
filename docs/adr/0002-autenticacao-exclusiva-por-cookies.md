# Autenticação exclusiva por cookies na mesma origem

Frontend e API compartilham a origem, com as novas rotas de autenticação sob `/api/auth`. A padronização global do prefixo `/api`, incluindo health, fica para outra issue e não faz parte da #1. Usamos JWTs exclusivamente em cookies HttpOnly e dependências pequenas de autenticação por cookie, em vez de adaptar OAuth2PasswordBearer, que extrai tokens do header Authorization. Essa decisão substitui explicitamente o requisito inicial de OAuth2 Password Bearer e evita expor tokens ao JavaScript ou manter dois transportes. Decisão aceita na [especificação de autenticação (#1)](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1), ainda pendente de implementação.

## Consequências

- Cookies sem Domain, com SameSite=Lax e Secure em produção; exceção explícita para HTTP local. Tokens não aparecem nos corpos das respostas nem em localStorage.
- Toda escrita, inclusive cadastro, login, refresh e logout, exige `X-CSRF-Protection: 1` e valida Origin contra a origem configurada, com fallback para a origem de Referer. Sem ambos, rejeita. Comparar origens completas, não prefixos ou sufixos de strings.
- Operações com corpo aceitam somente JSON. GET não altera estado e não há CORS permissivo. SameSite é defesa adicional, não substituto dessas verificações.
- O header CSRF não contém segredo: a proteção depende da política de mesma origem do navegador e da validação de origem. A dependência não deve anunciar Bearer no OpenAPI nem aceitar Authorization como alternativa.
- Clientes não navegador precisam obedecer ao contrato de cookies e escrita. Publicação cross-origin ou suporte a Bearer exigirão revisão do contrato e da proteção CSRF.
- A entrega acadêmica exige apenas instruções para execução local na mesma origem, sem roteiro de publicação ou preparação para operação em produção.
