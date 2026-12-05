# Template da issue

```markdown
<Uma frase: o que o item entrega e para quê.>

Origem: RF-00X, UC-0Y.
Depende de #N (motivo curto). Relacionada: owner/repo#M.

## Todo

- [ ] <Ação concreta, começando por verbo no infinitivo.>
- [ ] <…>

## Critérios de Aceite

- [ ] Com <condição>, <a tela/a API/o comando> <resultado observável>.
- [ ] <…>

## Definição de Pronto

<copiar de projeto.md, conforme o repositório de destino>
```

## Regras

- A primeira linha cabe numa frase. Ela diz o resultado, não a implementação.
- `Origem:` vem do draft criado pela `alimentar-backlog`. Mantenha-a: é o rastro
  do item até o requisito. Se o item não vem de um RF/UC, omita a linha.
- A linha `Depende de` só existe se houver dependência. Ela repete, em texto,
  os bloqueios nativos registrados no GitHub, para quem lê a issue. Use
  `owner/repo#N` quando a dependência estiver no outro repositório. Para
  item que ainda não tem número, use um marcador provisório (`#B1`, `#B2`…).
- `Relacionada:` aponta issues antigas que tratam do mesmo assunto, como as do
  repositório do Carlos, sem torná-las bloqueio.
- **Todo**: passos que quem pega a task executa. Cite arquivos, rotas,
  comandos `make` e contratos da API quando a investigação os encontrou. Um passo
  por item. Sub-itens só para listar regras de um mesmo passo.
- **Critérios de Aceite**: poucos e simples. Cada um é verificável por alguém
  que usa o sistema ou roda um comando, sem ler o código.
- Quando o grupo quer deixar a solução aberta (ex.: axios ou openapi-ts),
  liste as opções com prós e contras antes do `## Todo` e ponha no Todo
  "Escolher a abordagem e registrar no PR o motivo da escolha."

## Exemplo (frontend)

```markdown
Ligar a tela Criar conta a `POST /api/auth/register`, com o formulário igual ao contrato da API.

Depende de #41 (cliente do backend). Relacionada: FRONT 04.3 (#26).

## Todo

- [ ] Remover os campos CPF e Telefone do formulário. A API recebe somente `nome`, `email` e `senha`.
- [ ] Enviar `nome`, `email` e `senha` para `POST /api/auth/register`.
- [ ] Com `422`, mostrar cada `msg` da resposta no campo indicado pelo último item de `loc`.
- [ ] Com `409`, mostrar "E-mail já cadastrado." no campo E-mail.
- [ ] Com `201`, abrir a tela Entrar com o e-mail preenchido. O cadastro não autentica o usuário.

## Critérios de Aceite

- [ ] Com dados válidos, a conta é criada e a tela Entrar abre com o e-mail preenchido.
- [ ] Com um e-mail já cadastrado, a tela mostra "E-mail já cadastrado." no campo E-mail.
- [ ] O formulário não tem os campos CPF e Telefone.

## Definição de Pronto

- [ ] `pnpm typecheck` e `pnpm build` passando localmente.
- [ ] Verificação manual descrita no PR.
- [ ] Documentação pertinente atualizada.
```

## Exemplo (item de decisão)

```markdown
Definir com o grupo o catálogo do hotel: os tipos de acomodação, suas fotos e amenidades e as acomodações de cada tipo.

## Todo

- [ ] Escrever nesta issue o rascunho do catálogo, partindo das suítes da landing.
- [ ] Apresentar o rascunho ao grupo.
- [ ] Registrar a versão aprovada no corpo desta issue.

## Critérios de Aceite

- [ ] Com a issue fechada, o corpo traz a versão aprovada.

## Definição de Pronto

- [ ] Aprovação do grupo registrada nesta issue.
```
