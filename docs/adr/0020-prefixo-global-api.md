# Prefixo global `/api`

Toda rota da API, inclusive health e a documentação OpenAPI, fica sob `/api`. Frontend e API compartilham a origem ([ADR 0002](0002-autenticacao-exclusiva-por-cookies.md)), e o proxy reverso os separa pelo prefixo: encaminha `/api/*` à API sem reescrever o caminho. O prefixo é declarado uma única vez, em `API_PREFIX` (`http/routing.py`), e o `app.py` o aplica ao incluir cada router; o `router.py` de cada módulo declara só o próprio caminho, como `/auth`.

## Consequências

- A API não publica nada fora de `/api`. O resto da origem pertence ao frontend, inclusive páginas para as quais a API gera links, como `/redefinir-senha`.
- `/api/health`, `/api/docs`, `/api/redoc` e `/api/openapi.json` ficam acessíveis pelo proxy, de propósito. O health responde só `{"status": "ok"}` e não expõe detalhes do banco.
- O caminho dos cookies de sessão deriva do prefixo (`f"{API_PREFIX}/auth"`), porque precisa coincidir com o caminho que o navegador vê.
- A API responde nos mesmos caminhos com ou sem proxy, então `make dev` e o Compose dispensam reescrita.

## Alternativas descartadas

O proxy remover o prefixo deixaria as rotas da API em `/auth/...`, mas os cookies continuariam precisando de `Path=/api/auth`, um caminho que a própria API não serve. Sem o proxy, o navegador deixaria de enviá-los. O `root_path="/api"` do FastAPI resolve justamente esse cenário de prefixo removido pelo proxy e não cria rotas sob `/api`. Repetir `/api` no `prefix` de cada router espalharia o prefixo pelos módulos, e um módulo novo poderia esquecê-lo.
