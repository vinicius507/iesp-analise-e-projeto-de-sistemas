# Aegir Hotel - Backend

Veja o [índice da documentação](docs/README.md) para requisitos, arquitetura e decisões.

## Demonstração local

Requisitos: Python 3.15, `uv`, Docker e Docker Compose.

1. Execute `uv sync --locked` e copie `.env.example` para `.env` (sem sobrescrever sua configuração existente).
2. Gere um segredo com `uv run python -c "import secrets; print(secrets.token_urlsafe(48))"` e preencha `JWT_SECRET` no `.env`. O segredo é obrigatório, tem mínimo de 32 caracteres e não deve ser versionado.
3. Mantenha `AUTH_ORIGIN=http://localhost:8000` e `AUTH_ALLOW_LOCAL_HTTP=true` para permitir explicitamente cookies sem Secure no HTTP local. Origens HTTPS usam Secure; HTTP fora de localhost/loopback é rejeitado.
4. Execute `make db-up`, `make migrate` e `make dev`. Migrations são explícitas, nunca executadas no startup.
5. Use a API em `http://localhost:8000`. Qualquer frontend da demonstração deve ser servido nessa mesma origem, incluindo porta. Não há CORS permissivo.

A API mantém `GET /health`. A autenticação usa:

| Método | Rota | Resultado |
| --- | --- | --- |
| POST | `/api/auth/register` | JSON com `nome`, `email` e `senha`; 201 com identificação pública, sem login automático |
| POST | `/api/auth/login` | JSON com `email` e `senha`; 204 e cookies |
| GET | `/api/auth/me` | 200 com identificação pública, ou 401 |
| POST | `/api/auth/refresh` | 204 e substituição dos dois cookies |
| POST | `/api/auth/logout` | 204 e remoção dos cookies, mesmo já desconectado |

Toda escrita exige `X-CSRF-Protection: 1` e `Origin` igual a `AUTH_ORIGIN`; na ausência de Origin, aceita a origem de `Referer`. Ausência ou divergência retorna 403. Cadastro/login aceitam somente `application/json` (415 para outro formato). Clientes de terminal também devem enviar esses headers e manter um cookie jar.

Nome é normalizado somente nas extremidades, com 3–125 caracteres. Senha aceita 8–128 caracteres, inclusive espaços e Unicode, sem trim. E-mail é normalizado para minúsculas e único sem distinção de caixa (409 no conflito). Login inválido retorna 401 com mensagem genérica. A identificação pública inclui `id`, `nome`, `email`, `criado_em` e `atualizado_em`, nunca hash ou tokens. Erros de validação de entrada retornam 422 com `{"detail": [{"loc": ["body", "campo"], "type": "codigo", "msg": "Mensagem em português."}]}`, sem valores recebidos ou contexto bruto. Códigos Pydantic são preservados; formato de e-mail inválido usa `email_invalid`. O frontend deve usar `type`, não comparar `msg`. Veja o [contrato de validação](docs/04-ARQUITETURA-BACKEND.md#validação-de-entrada-http).

Erros esperados de identidade usam `{"detail": "..."}`: login inválido retorna “E-mail ou senha inválidos.”; autenticação ausente/inválida retorna “Autenticação inválida.”; conflito retorna “E-mail já cadastrado.”, sem expor o endereço. CSRF é verificado antes do formato do corpo: quando ambos falham, a resposta é 403.

O login verifica Argon2 também para contas inexistentes, usando um hash fictício preparado uma vez na inicialização. Isso mitiga diferenças de falha, sem garantir tempo constante. O cadastro ainda permite enumeração pelo conflito de e-mail; não há verificação de titularidade nem rate limiting.

### Cookies e limitações aceitas

Os cookies `access_token` e `refresh_token` são HttpOnly, SameSite=Lax, sem Domain e com Path=`/api/auth`. Não há autenticação por Bearer nem tokens no corpo da resposta.

Access dura 5 minutos; refresh dura 7 dias. Cada renovação reinicia ambos os prazos a partir daquele instante. Tokens anteriores continuam válidos até seus próprios vencimentos. Logout apenas apaga cookies: não revoga cópias, não encerra outros logins e não impede a reutilização de refresh. Um refresh copiado pode manter uma cadeia de renovações indefinidamente se usado antes de cada vencimento. Não há tabela de sessões ou detecção de reutilização. São limitações deliberadas da demonstração acadêmica, não uma solução de operação em produção.

### Verificação

- `uv run --locked pytest -q`: suíte completa; integração usa PostgreSQL 18 via Testcontainers e exige Docker.
- `make check`: lint e formatação.
- `basedpyright src/aegir_hotel/app.py src/aegir_hotel/core/config.py src/aegir_hotel/core/errors.py src/aegir_hotel/core/transactions.py src/aegir_hotel/modules/identity src/aegir_hotel/security src/aegir_hotel/http`: verificação opcional com o executável instalado. Os [stubs locais de PyJWT](typings/README.md) são configurados em `pyproject.toml`.
