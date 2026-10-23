# Stubs locais

`jwt/__init__.pyi` descreve o recorte de PyJWT 2.15 usado na autenticação:
`encode`, `decode` com chaves simétricas e `InvalidTokenError` (reexportada
da biblioteca). Não pretende descrever toda a API de PyJWT.

PyJWT inclui `py.typed`, mas sua tipagem expõe tipos desconhecidos da dependência
opcional de criptografia e retorna claims como `Any`. O stub local retorna
`object`, exigindo validação/narrowing antes do uso das claims.
Não usamos `types-PyJWT` 1.7.1: esses stubs correspondem à API 1.x.

Ao atualizar PyJWT ou usar outra parte da API, conferir as assinaturas da
biblioteca e atualizar este recorte. Os testes HTTP continuam executando a
biblioteca real, inclusive assinatura, claims e expiração.
