# Arquitetura

As regras em vigor no código, por assunto. Os [ADRs](README.md#decisões) dão o porquê e registram a história. Um PR que cria ou muda um ADR ou uma regra de código atualiza este arquivo, e `tests/test_conventions.py` verifica que todo ADR é linkado aqui.

## Pacotes

- `core/`: configuração, banco, transações, tabelas geradas, envio de e-mail e `DomainError`. Não conhece módulos.
- `http/`: mecanismos HTTP reutilizáveis, como o `APIRouter`, a declaração de exceções e a validação. Não conhece módulos.
- `modules/`: fatias verticais, uma pasta por módulo, com seus adaptadores. A dependência vai de módulo para infraestrutura, nunca o contrário ([ADR 0006](adr/0006-fronteiras-de-dominio-seguranca-e-http.md)).
- `app.py`: compõe a aplicação, incluindo os routers e as tags de cada módulo.
- `scripts/`: processos administrativos executados fora da API. Esses scripts podem escrever diretamente no banco, mas devem reaproveitar validações e mecanismos dos módulos, não virar casos de uso HTTP nem modificar `src/aegir_hotel/modules/`. Um script administrativo não recebe o comportamento HTTP nem a coordenação transacional por ser um endpoint ausente.

Todo módulo tem um `router.py` que exporta `router` e `TAGS`, e uma pasta `tests/<módulo>/`; `tests/test_conventions.py` verifica os dois.

`health` é um módulo técnico, em inglês, que segue a forma de módulo.

`conta` é um módulo só coordenador, sem tabela: a exclusão de conta muda dados da identidade, de reservas, da aparência e das preferências pelos serviços públicos deles ([ADR 0028](adr/0028-exclusao-de-conta-encerra-o-acesso-e-mantem-a-identidade.md)).

Hash de senha, tokens, recuperações e alterações de e-mail são arquivos da identidade, não um pacote próprio ([ADR 0008](adr/0008-mecanismos-de-autenticacao-na-identidade.md)). A recuperação de senha e a alteração de e-mail geram os tokens de uso único com `one_time_tokens.py`.

## Composição, fronteiras e transações

- A árvore `Route → Service → Repository → DatabaseSession` é composta por dependências de classe: cada camada declara as suas com `Depends` no construtor. Não há contêiner de injeção nem interfaces abstratas ([ADR 0004](adr/0004-composicao-por-dependencias-de-classe.md)).
- Classes injetáveis com comportamento levam o sufixo `Service`, e as de persistência, `Repository`. O sufixo indica o papel, não a camada: `TokensService` e `AuthCookiesService` são mecanismos, e `IdentidadeService` reúne casos de uso.
- O `service.py` tem o `<Módulo>Service`, com os casos de uso centrais do módulo. Um processo com nome próprio no glossário pode ter seu `<Termo>Service` no arquivo do termo, junto com seus mecanismos, como o `RecuperacaoSenhaService` em `recuperacoes.py` e o `AlteracaoEmailService` em `alteracoes_email.py`.
- Em identidade, o router é o adaptador HTTP: lê e grava cookies com o `AuthCookiesService` e traduz exceções. Os casos de uso emitem e validam tokens com o `TokensService` e não conhecem `Request` nem `Response`:

  ```
  router ─┬─ AuthCookiesService
          ├─ IdentidadeService ──────── TokensService, SenhaService, UsuariosRepository,
          │                             RecuperacoesSenhaRepository, AlteracoesEmailRepository,
          │                             TransactionService
          ├─ RecuperacaoSenhaService ── SenhaService, UsuariosRepository, RecuperacoesSenhaRepository,
          │                             AlteracoesEmailRepository, TransactionService,
          │                             EmailRecuperacaoSenhaService
          └─ AlteracaoEmailService ──── SenhaService, UsuariosRepository, RecuperacoesSenhaRepository,
                                        AlteracoesEmailRepository, TransactionService,
                                        EmailAlteracaoEmailService
  get_sessao_atual ── AuthCookiesService, TokensService   (sem banco)
  get_sessao_ativa ── get_sessao_atual, IdentidadeService, TransactionService
  ```
- Um módulo lê os dados de outro por um serviço público, recebido por `Depends`, que devolve objetos de domínio; nunca pelos repositories ou tabelas dele ([ADR 0005](adr/0005-fronteiras-modulares-e-transacoes.md), [ADR 0022](adr/0022-leitura-do-catalogo-por-servico-publico.md)). O serviço público não abre transação: a leitura e a escrita correm na transação de quem chama. Hoje há estes contratos:
  - identidade expõe `Sessao`, `SessaoAtual` e `SessaoAtiva`, e o `IdentidadeService.buscar_usuario`, que busca um usuário pelo id; a confirmação da reserva o chama depois do commit, para enviar o e-mail ao cliente. Para os outros módulos, o `IdentidadeService.exigir_ativo` trava a linha do usuário e recusa a conta excluída. Para a exclusão de conta, expõe `conferir_senha`, `gerar_senha_descartada`, `bloquear_para_exclusao` e `encerrar`;
  - catálogo expõe o `CatalogoService`, em `catalogo/service.py`, que busca o tipo de acomodação pelo código, lista as acomodações de um tipo, por número em ordem de bytes, e busca de uma vez o tipo de cada acomodação de uma lista, usado para montar uma página de reservas sem uma consulta por reserva;
  - pagamentos expõe o `PagamentosService`, em `pagamentos/service.py`, que gera o pagamento PIX simulado de uma reserva, acha a reserva pelo token do link e confirma o PIX, marcando a cobrança como paga. No cancelamento da reserva, cancela a cobrança e o PIX pendentes, ou reembolsa a cobrança paga ([ADR 0024](adr/0024-pagamento-pix-simulado-em-modulo-proprio.md));
  - reservas expõe o `ReservasService.encerrar_por_exclusao`, que cancela as reservas pendentes do cliente, ou recusa a exclusão quando há reserva paga por vir;
  - aparência e preferências expõem o `apagar_do_usuario` dos seus serviços, que apaga os dados do usuário.

  ```
  reservas/router ──┐
  pagamentos/router ┴─ ReservasService ─┬─ CatalogoService ─── TiposAcomodacaoRepository, AcomodacoesRepository
                                        ├─ PagamentosService ─ CobrancasRepository, PagamentosPixRepository
                                        ├─ IdentidadeService ─ UsuariosRepository
                                        ├─ EmailConfirmacaoReservaService ─ EmailService
                                        ├─ ReservasRepository
                                        └─ TransactionService

  conta/router ─┬─ AuthCookiesService
                └─ ContaService ─┬─ IdentidadeService
                                 ├─ ReservasService
                                 ├─ AparenciaService ──── AparenciasRepository, IdentidadeService
                                 ├─ PreferenciasService ─ PreferenciasRepository, IdentidadeService
                                 ├─ EmailExclusaoContaService ─ EmailService
                                 └─ TransactionService
  ```
- Cada módulo é dono das alterações dos seus dados. Repositories são internos e só escrevem nas tabelas do próprio módulo, mesmo com o arquivo de tabelas compartilhado. Integrações usam contratos explícitos e preferem referências por ID ([ADR 0005](adr/0005-fronteiras-modulares-e-transacoes.md)).
- `pagamentos` é dono de `cobrancas` e `pagamentos_pix`. Todo caso de uso que muda o status da reserva fica no `ReservasService`, que abre a transação e chama o `PagamentosService`. Em todo fluxo, a reserva é travada antes da cobrança e do PIX ([ADR 0024](adr/0024-pagamento-pix-simulado-em-modulo-proprio.md)).
- Na identidade, todo fluxo que escreve trava primeiro a linha do usuário, e só depois as recuperações de senha e as alterações de e-mail. A troca de senha trava a linha com o `UPDATE` da senha. Os outros fluxos chamam `UsuariosRepository.travar` ou `travar_por_email`, com `FOR NO KEY UPDATE`, que não bloqueia as chaves estrangeiras de outras tabelas ([ADR 0027](adr/0027-alteracao-de-email-confirmada-pelo-novo-email.md)).
- A exclusão de conta trava a linha do usuário com `FOR UPDATE`, antes das reservas. Todo fluxo que escreve dados do usuário em outro módulo chama antes `IdentidadeService.exigir_ativo`, com `FOR KEY SHARE`. Esse lock só conflita com o `FOR UPDATE`. A ordem é: usuário, reservas por `id`, cobrança, PIX, aparência, preferências, recuperações de senha e alterações de e-mail ([ADR 0028](adr/0028-exclusao-de-conta-encerra-o-acesso-e-mantem-a-identidade.md)).
- A rotina periódica de expiração de reservas pendentes inicia no `lifespan` de `app.py` quando `EXPIRATION_INTERVAL_SECONDS > 0` (padrão `300`, `0` desativa). Como roda fora das rotas HTTP, ela chama a fábrica `executar_expiracao` em `reservas/service.py`, que monta `PagamentosService` por `criar_pagamentos_service` em `pagamentos/service.py` e compartilha a lógica com `ReservasService.expirar_pendentes`. A rotina abre a transação com `begin(ator="sistema")`, trava as reservas pendentes com `FOR UPDATE SKIP LOCKED`, cancela a cobrança e o PIX pendentes por `PagamentosService.cancelar_da_reserva` e altera o status da reserva para `CANCELADA`, preservando a ordem de lock.
- O caso de uso coordenador delimita a transação, com o `TransactionService` de `core/transactions.py`. A dependência de sessão não faz commit automático, e repositories podem fazer `flush`, mas não commit.

O exemplo vigente da composição é o módulo [`health`](../src/aegir_hotel/modules/health/), testado em [`tests/health/test_api.py`](../tests/health/test_api.py). O arquivo `test_health.py` citado no ADR 0004 não existe mais. A troca de uma dependência por override aparece em [`tests/identidade/test_api.py`](../tests/identidade/test_api.py).

## Erros

- `DomainError` é uma falha esperada do domínio, com mensagem pública segura e sem status HTTP. A mensagem não leva dados pessoais ([ADR 0006](adr/0006-fronteiras-de-dominio-seguranca-e-http.md)).
- Endpoints e dependências declaram o que traduzem para HTTP com `@handles_exception`. A mesma declaração trata e documenta a resposta ([ADR 0012](adr/0012-tratamento-de-excecoes-declarado-nos-adaptadores.md)).
- Falhas que não são de domínio, como o JSON obrigatório e o banco indisponível, são exceções comuns declaradas da mesma forma, sem `HTTPException`.
- Exceções declaradas são instanciáveis sem argumentos, e cada uma tem um único status em todo o app. Só o tipo exato é tratado; o resto propaga, sem captura geral.
- Erros respondem `{"detail": "<mensagem>"}`. Erros de entrada (422) respondem `detail` como uma lista.

## Autenticação e sessão

- Access token de 5 minutos e refresh de 7 dias, em JWTs sem estado no servidor. Cada renovação emite um novo par, e nenhum token é revogado: o logout só remove os cookies ([ADR 0001](adr/0001-autenticacao-jwt-stateless.md)). A exceção é a redefinição de senha: a renovação recusa o refresh emitido antes dela, comparando o `iat` com `senha_alterada_em` truncada em segundos, e o access token já emitido vale até expirar ([ADR 0018](adr/0018-redefinicao-de-senha-recusa-refresh-anterior.md)).
- A alteração do nome e a troca de senha emitem uma nova sessão nos cookies: quem alterou continua autenticado e já vê o nome novo. A troca de senha grava em `senha_alterada_em` o mesmo instante do `iat` dos tokens novos, e a senha atual errada responde `403`, porque o `401` quer dizer sessão encerrada ([ADR 0026](adr/0026-alteracoes-da-conta-mantem-a-sessao-de-quem-alterou.md)).
- A alteração de e-mail também exige a senha atual, com o mesmo `403`. O novo e-mail só vale depois da confirmação pelo token enviado a ele, e o e-mail atual recebe um aviso. Toda solicitação invalida as alterações de e-mail abertas. Com um e-mail já cadastrado, a API responde o mesmo `204` e não envia mensagem. A confirmação não emite sessão nem altera `senha_alterada_em`, e invalida os links de recuperação abertos. A troca e a redefinição de senha também invalidam as alterações de e-mail abertas ([ADR 0027](adr/0027-alteracao-de-email-confirmada-pelo-novo-email.md)).
- Os tokens trafegam só em cookies `HttpOnly`, na mesma origem. O access vale para `Path=/api` e chega às rotas protegidas de qualquer módulo; o refresh fica restrito a `Path=/api/auth`. O logout apaga cada cookie no seu próprio caminho. Não há Bearer nem CORS permissivo ([ADR 0002](adr/0002-autenticacao-exclusiva-por-cookies.md), [ADR 0025](adr/0025-sem-perfil-na-sessao.md)). A exceção é a confirmação do pagamento PIX, sem sessão: o token do link, enviado no corpo de um `POST`, é a credencial ([ADR 0024](adr/0024-pagamento-pix-simulado-em-modulo-proprio.md)).
- O access token é a **Sessão**: carrega o `Usuario` e é lido sem consultar o banco. Rotas protegidas de qualquer módulo declaram `sessao: SessaoAtual`, de `identidade/dependencies.py` ([ADR 0011](adr/0011-sessao-no-access-token.md)). Não há perfil: todo usuário é cliente, e nenhuma rota responde 403 por perfil ([ADR 0025](adr/0025-sem-perfil-na-sessao.md); substitui o [ADR 0021](adr/0021-perfil-na-sessao.md)).
- A renovação consulta o banco, e a `SessaoAtual` não. Por isso, dados alterados podem ficar defasados por até 5 minutos, e o payload só leva o que o próprio usuário pode ler ([ADR 0009](adr/0009-usuario-autenticado-no-access-token.md)).
- As rotas que escrevem dados do usuário declaram `sessao: SessaoAtiva`, que consulta o banco e recusa com `401` a sessão de uma conta excluída. As rotas que só leem usam `SessaoAtual`. A conta excluída não autentica, não renova a sessão e não aparece em nenhuma leitura da identidade ([ADR 0028](adr/0028-exclusao-de-conta-encerra-o-acesso-e-mantem-a-identidade.md)).

## E-mail

O `EmailService` de `core/emails.py` agenda o envio em `BackgroundTasks`, e o caso de uso só o chama depois do commit. A entrega não é garantida: a falha fica no log, só com o tipo da exceção, sem reenvio nem outbox. Não há autenticação nem TLS no SMTP atual, destinado ao Mailpit local ([ADR 0019](adr/0019-envio-de-email-sem-garantia-de-entrega.md)).

Há quatro usos do `EmailService`: a recuperação de senha e a alteração de e-mail, na identidade, a confirmação da reserva, em `reservas/emails.py`, enviada depois do commit da confirmação pelo pagamento, e a despedida da exclusão de conta, em `conta/emails.py`, com as reservas canceladas. Para obter o nome e o e-mail do cliente, `reservas` usa `IdentidadeService.buscar_usuario`, uma leitura pública da identidade que não abre transação, como o `CatalogoService` ([ADR 0022](adr/0022-leitura-do-catalogo-por-servico-publico.md)).

## Estado no processo

Settings, engine e hash fictício de senha vivem no processo, não em `app.state`. `get_settings()` e `get_engine()` são dependências em cache, e `create_app()` não recebe configuração. Os testes trocam os dois por `app.dependency_overrides`, com a fixture `make_app` ([ADR 0013](adr/0013-estado-da-aplicacao-no-processo.md)).

## Persistência

O schema é definido só por migrations em SQL, e `core/tables.py` é gerado a partir delas e nunca editado à mão ([ADR 0014](adr/0014-migrations-em-sql-e-tabelas-geradas.md), que substitui o [ADR 0003](adr/0003-sqlmodel-na-persistencia-assincrona.md)). O procedimento está no [guia de contribuição](../CONTRIBUTING.md#migrations-e-tabelas).

Nos repositories, consulte as classes geradas com SQLAlchemy 2 e devolva objetos de domínio:

- padrão: `select(Tabela)` + `scalars()` e `Dominio.model_validate(obj, from_attributes=True)`;
- projeções pequenas e agregações (`count`, `exists`): desempacote a tupla (`id, email = row`), pois `row.atributo` não é tipado;
- projeção validada direto para o domínio só quando trazer a linha inteira for caro de verdade;
- objeto de domínio com parte que pertence a outro módulo: o repository devolve uma `NamedTuple` tipada com os campos próprios e o ID da referência, e o service completa o objeto com o serviço público do outro módulo, como `StoredReserva` em `reservas/repository.py`;
- objeto com coleções de filhos: uma query só, com cada coleção agregada e ordenada no PostgreSQL por `jsonb_agg` numa subquery correlacionada, e a linha validada direto para o domínio, como em `catalogo/repository.py`. O `jsonb` não preserva `numeric`, `uuid` nem `timestamptz`: dinheiro e instantes ficam fora das coleções agregadas, e um teste com filhos confere o payload completo, pois as chaves do JSON não são checadas pelo tipo.

Todo `UPDATE` em uma tabela com `atualizado_em` define `atualizado_em = func.now()`; não há trigger para esse campo. A regra não se aplica a tabelas sem essa coluna, como `recuperacoes_senha` e `alteracoes_email`. A exceção é a gravação da senha, na troca e na redefinição: `atualizado_em` recebe o instante da aplicação, o mesmo de `senha_alterada_em` ([ADR 0026](adr/0026-alteracoes-da-conta-mantem-a-sessao-de-quem-alterou.md)).

Criar uma reserva ou mudar seu status gera um evento de auditoria por trigger. Para escrever em `reservas`, o caso de uso abre a transação com `TransactionService.begin(ator=...)`; sem o ator, a escrita falha ([ADR 0017](adr/0017-auditoria-de-reserva-por-trigger.md)).

O teste do ciclo da sessão citado no ADR 0003 está hoje em [`tests/core/test_database.py`](../tests/core/test_database.py).

## HTTP e OpenAPI

Respostas usam o objeto de domínio diretamente quando o contrato coincide com ele; um schema de resposta só existe quando o contrato diverge. Entradas ficam em schemas próprios, e as regras de validação de valores definidos pelo usuário ficam só neles. Campos sensíveis nunca entram em objetos de domínio expostos ([ADR 0010](adr/0010-objetos-de-dominio-como-saida-http.md)).

Valores em dinheiro, como a diária de catálogo, são `numeric(12, 2)` no banco, `Decimal` no domínio e uma string decimal com duas casas no JSON, como `"1280.00"`, nunca `float`. A string vem da serialização padrão do Pydantic para `Decimal`, sem serializer próprio.
A documentação OpenAPI, publicada em `/api/docs` e `/api/redoc`, é gerada das próprias rotas. Ao criar uma rota:

1. Use o `APIRouter` de `aegir_hotel.http.routing`, não o do FastAPI. Ele trata e documenta as exceções declaradas e o 422 de validação. Dependências comuns ficam no router do módulo: as passadas em `app.include_router(..., dependencies=...)` não são tratadas.
2. Declare `summary` e `description` em português, com os termos do [glossário](../GLOSSARY.md). O `operationId` é o nome da função da rota, que segue a regra de [idioma](#idioma).
3. Declare `response_description` com o resultado da operação, como `"Usuário cadastrado."`, e um exemplo de sucesso em `responses` quando a resposta tiver corpo.
4. Declare as exceções traduzidas para HTTP com `@handles_exception`, abaixo de `@router.<método>`; acima dele, o decorator não tem efeito. Declare no endpoint o que ele lança e na dependência o que ela lança: toda rota que usar a dependência trata e documenta a exceção. A descrição padrão é a mensagem pública da exceção; use `description=` quando a mensagem não bastar.
5. Declare exemplos de entrada no schema de entrada (`json_schema_extra`) e descrições de campo nos objetos de domínio expostos, sem exemplos no domínio.

```python
@router.post(
    "/register",
    summary="Cadastrar usuário",
    description="Cadastra um usuário a partir do nome e das credenciais.",
    status_code=201,
    response_description="Usuário cadastrado.",
    responses={201: {"content": {"application/json": {"example": USUARIO_EXAMPLE}}}},
)
@handles_exception(EmailJaCadastrado, status_code=409)
async def register(...) -> Usuario: ...
```

Listas que crescem sem limite são paginadas por cursor, não por número de página. A resposta é `{"itens": [...], "proximo_cursor": ...}`. O parâmetro `tamanho` vai de 1 a 50, com padrão 10. O cursor é o `id` do último item da página, e a página seguinte traz os itens com `id` menor que ele, em ordem de `id` decrescente. Como o `id` é `uuidv7`, essa ordem equivale a `criado_em` decrescente, e um item criado entre duas páginas não desloca as seguintes. O `proximo_cursor` é nulo quando não há mais itens; para saber isso, o repository busca `tamanho + 1` linhas. A primeira rota paginada é `GET /api/reservas`.

Tags novas são descritas em `TAGS`, no `router.py` do módulo, e incluídas em `TAGS`, em `app.py`.

[`tests/http/test_openapi.py`](../tests/http/test_openapi.py) e [`tests/http/test_errors.py`](../tests/http/test_errors.py) falham se uma operação ficar sem resumo, descrição, tag única ou exemplo de sucesso, se restar uma descrição padrão em inglês do FastAPI, se uma tag usada não for descrita ou uma descrita não for usada, se uma rota não usar o `APIRouter` do projeto ou se uma exceção declarada não aparecer no schema. Toda rota que usa a sessão declara `security` com `AccessCookie`, e só `/api/auth/refresh` declara `RefreshCookie`.

Todas as rotas, inclusive health e a documentação, ficam sob o prefixo global `/api` (`API_PREFIX`, em `http/routing.py`). O `app.py` aplica o prefixo ao incluir cada router; o `router.py` do módulo declara só o próprio caminho, como `/auth` ([ADR 0020](adr/0020-prefixo-global-api.md)).

As imagens enviadas da aparência são a única exceção ao JSON: o envio recebe os bytes da imagem no corpo, e a leitura devolve `image/webp`. O servidor abre a imagem com o Pillow, reduz o tamanho e regrava a imagem em WebP, sem metadados. Só então guarda o resultado. O corpo é documentado como `string` `binary`, sem exemplo, e a resposta `image/webp` dispensa o exemplo JSON ([ADR 0023](adr/0023-imagens-da-aparencia-em-corpo-binario.md)).

## Idioma

- O código é escrito em inglês. O português fica reservado para termos de domínio do [glossário](../GLOSSARY.md), como `Usuario` e `cadastrar`, e para textos lidos pelo consumidor da API, como mensagens de erro e documentação OpenAPI ([ADR 0007](adr/0007-idioma-do-codigo.md)).
- O nome de uma pasta ou arquivo segue o que ele nomeia: termo do glossário em português (`identidade/`, `senhas.py`); papel estrutural (`router`, `schemas`), mecanismo técnico (`tokens.py`) e módulo técnico (`health`) em inglês. Termo novo entra no glossário antes de virar pasta ou arquivo ([ADR 0015](adr/0015-idioma-dos-nomes-de-pastas-e-arquivos.md)).

## Visibilidade

- Use o prefixo `_` apenas em atributos e métodos internos de classes; o basedpyright acusa o acesso de fora da classe em `src/`. No nível de módulo, não use prefixo: as fronteiras vêm dos módulos e das camadas, não dos nomes.
