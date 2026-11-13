# Mecanismos de autenticação pertencem à identidade

> **Nota:** `NaoAutorizado` e `RequireJSON` foram renomeados para `NaoAutenticado` e `require_json` pelo [ADR 0012](0012-tratamento-de-excecoes-declarado-nos-adaptadores.md). As decisões continuam válidas. A preparação do hash fictício no lifespan e o nome `initialize` foram substituídos pelo [ADR 0013](0013-estado-da-aplicacao-no-processo.md): ele é calculado uma vez por processo, na definição de `SenhaService`. O autenticador foi removido: `IdentidadeService.renovar` traduz as falhas do `TokensService` para `NaoAutenticado`, e `get_sessao_atual` faz o mesmo na leitura da sessão.

O hash de senha e a emissão e validação de JWTs passam a ser arquivos do módulo de identidade, em layout plano, e o pacote `security/` deixa de existir. O [ADR 0006](0006-fronteiras-de-dominio-seguranca-e-http.md) os extraiu para reutilização, mas o reuso era especulativo: identidade sempre foi o único consumidor, e o adaptador de cookies precisava importar os prazos dos tokens do pacote externo. Prazos, tipos de token (access e refresh) e o tratamento da senha são política de identidade, conforme a [especificação #16](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/16).

## Consequências e trade-offs

- `senhas.py` é arquivo de domínio: `SenhaService` usa o termo **Senha** do [glossário](../../GLOSSARY.md) em seus métodos (`gerar_hash`, `verificar`) e recebe o tipo `Senha`, sem política. A preparação do hash fictício no lifespan mantém o nome técnico `initialize`.
- `tokens.py` permanece técnico e em inglês: `TokensService` emite o par access + refresh e sinaliza falhas com uma exceção técnica.
- As restrições internas do ADR 0006 continuam, agora como regra de identidade. O serviço de senha não conhece schemas nem a política de cadastro, e ausência de credenciais nunca autentica: o hash fictício ainda é verificado. O serviço de tokens não conhece exceções de domínio, e o autenticador traduz suas falhas para `NaoAutorizado`.
- Outro módulo que precise de hash de senha ou de tokens terá de depender de identidade ou duplicar o mecanismo. Um segundo consumidor real justificaria nova extração, com contratos desenhados a partir dele.
- `http/` e `core/` seguem como infraestrutura; a parte do ADR 0006 sobre erros de domínio e `RequireJSON` continua válida.
