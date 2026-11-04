# Tratamento de exceções declarado nos adaptadores

Substitui em parte o [ADR 0006](0006-fronteiras-de-dominio-seguranca-e-http.md). Endpoints e dependências declaram com `@handles_exception(Excecao, status_code=..., description=None)` as exceções que traduzem para HTTP. Uma classe de rota própria, exposta pelo `APIRouter` de `http/`, percorre o endpoint e toda a árvore de dependências e usa essa mesma declaração para documentar a resposta no OpenAPI e para tratá-la. Deixamos de lado o mapeamento de tipos para status registrado pela composição e o handler global de `DomainError`: ao documentar os erros da API ([#5](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/5)), o mapeamento obrigava a repetir em cada rota os erros que ela produz e mantinha status, mensagem e documentação em três lugares, sem garantir que o documentado fosse o tratado.

## Consequências e trade-offs

- O domínio continua sem HTTP: o status fica no adaptador que traduz a exceção, não na exceção. Isso vale também para falhas HTTP próprias, como o JSON obrigatório, que viram exceções comuns tratadas da mesma forma em vez de `HTTPException`.
- Uma dependência declara uma vez o que lança. Toda rota que a usa, de qualquer módulo, trata e documenta essas exceções sem repeti-las, como o 401 de quem depende da sessão.
- A descrição padrão de cada resposta de erro é a mensagem pública da exceção, já em português. Docstrings continuam em inglês, conforme o [ADR 0007](0007-idioma-do-codigo.md). Por isso as exceções declaradas precisam ser instanciáveis sem argumentos.
- Exceções não declaradas continuam propagando; não há captura geral de falhas inesperadas. Só o tipo exato declarado é tratado: subclasses de uma exceção declarada também são não declaradas.
- As `responses` passadas à rota complementam as geradas e não podem repetir um status já documentado pelas declarações ou pelo 422; a rota falha ao ser construída.
- Perdemos a garantia estrutural de um status único por exceção que o mapeamento global dava. Um teste de convenções a recupera: cada exceção tem o mesmo status em todo o app, toda rota usa a classe de rota própria e toda declaração aparece no schema, o que também detecta o decorator aplicado acima de `@router.<método>`, onde não tem efeito.
- Categorias semânticas no domínio (`ConflictError` mapeado uma vez para 409) foram consideradas e descartadas: resolviam a repetição do status, mas ainda separavam documentação e tratamento. Status na própria exceção contrariaria o ADR 0006. `APIRouter` do FastAPI não aceita exception handlers.
- Dependências passadas em `app.include_router(..., dependencies=...)` não chegam à classe de rota e não teriam suas exceções tratadas. Dependências comuns ficam no `APIRouter` do módulo.
- Para refletir a terminologia do glossário, `NaoAutorizado` passa a se chamar `NaoAutenticado`. `RequireJSON` vira a função `require_json`, pois não guarda estado nem é injetada. ADRs anteriores mantêm os nomes da época.
