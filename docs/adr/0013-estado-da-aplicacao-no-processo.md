# Estado da aplicação no processo

Settings, engine e hash fictício de senha vivem no processo, não em `app.state`: `get_settings()` e `get_engine()` são dependências com `functools.cache`, e o hash fictício é um `ClassVar` de `SenhaService` calculado na importação. `create_app()` não recebe configuração; os testes trocam settings e engine por `app.dependency_overrides`, como o [ADR 0004](0004-composicao-por-dependencias-de-classe.md) já prevê. Decidido na [#11](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/11): `app.state` não é tipado, e cada consumidor precisava de um `Protocol` próprio e de um `cast` duplo não verificado, enquanto nada nesta aplicação exige estado diferente por app num mesmo processo.

## Consequências

- Sobrescrever `get_settings` não troca o banco: `get_engine()` lê `get_settings()` diretamente, pois `Settings` não é hashable. Testes de integração sobrescrevem os dois, por um helper comum.
- O lifespan resolve o engine respeitando os overrides (`app.dependency_overrides.get(get_engine, get_engine)()`). Isso valida o ambiente antes de aceitar requisições e descarta o engine efetivamente usado ao encerrar.
- `settings = Settings()` no topo do módulo foi descartado: validaria o ambiente na importação, antes das fixtures do pytest e de `migrations/env.py`, e copiaria a referência para cada importador, impedindo o override.
- O hash fictício só precisa usar os mesmos parâmetros do `PasswordHash` e existir antes da primeira verificação; por processo basta. Calculá-lo sob demanda deixaria a primeira tentativa de login com tempo diferente das demais.
- Descartados: lifespan state com `TypedDict` e subclasse tipada de `FastAPI`/`State`, que ainda exigem `cast`; overrides registrados pelo próprio `create_app(settings)`, que um `dependency_overrides.clear()` em teste apagaria sem aviso; registro de engines por URL, que exigiria descarte de vários engines; contêiner de injeção, que contraria o ADR 0004.
