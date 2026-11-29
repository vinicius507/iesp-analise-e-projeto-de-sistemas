# Configuração do Project

Dados fixos do Project e dos repositórios. Os IDs internos (`PVT_…`,
`PVTSSF_…`, IDs das colunas, IDs de repositório) mudam quando alguém altera o
Project: busque-os a cada execução com os comandos abaixo, nunca os copie de
uma sessão anterior.

## Identificação

| Item | Valor |
|---|---|
| Project | `6`, owner `vinicius507` (https://github.com/users/vinicius507/projects/6) |
| Repositório do backend | `vinicius507/iesp-analise-e-projeto-de-sistemas` (este repositório) |
| Repositório do frontend | `CarlosNeto-dev/aegir-hotel` (código em `front-end/`) |
| Clone local do frontend (padrão) | `../aegir-hotel`, relativo à raiz deste repositório |
| Branch de referência do frontend | `origin/develop` (a `main` não reflete a integração) |

Colunas do campo `Status`, na ordem do fluxo:
`Backlog` → `Todo` → `Em Progresso` → `Em Revisão` → `Feito`.

## Ler o frontend sem mexer no clone

Pergunte o caminho do clone e sugira `../aegir-hotel`. O clone pode ter
trabalho em andamento: não faça checkout, pull nem stash nele. Leia a partir de
`origin/develop`:

```bash
FE=../aegir-hotel
git -C "$FE" fetch origin develop
git -C "$FE" ls-tree -r --name-only origin/develop -- front-end/app | head
git -C "$FE" grep -n "auth/login" origin/develop -- front-end
git -C "$FE" show origin/develop:front-end/app/_shared/lib/data/places.ts
```

Sem caminho indicado, faça um clone raso no scratchpad:
`git clone --depth 1 --branch develop https://github.com/CarlosNeto-dev/aegir-hotel.git <scratchpad>/fe`.

## Descobrir IDs

```bash
P=$(gh project view 6 --owner vinicius507 --format json -q .id)
gh project field-list 6 --owner vinicius507 --format json \
  -q '.fields[] | select(.name=="Status") | {id, options}'
gh api graphql -f query='{repository(owner:"CarlosNeto-dev",name:"aegir-hotel"){id}}' -q .data.repository.id
gh api graphql -f query='{repository(owner:"vinicius507",name:"iesp-analise-e-projeto-de-sistemas"){id}}' -q .data.repository.id
```

## Listar itens

```bash
gh project item-list 6 --owner vinicius507 --limit 200 --format json | jq -r '.items[]
  | "\(.status) | \(.content.type) | \(.content.repository // "draft") #\(.content.number // "-") | \(.title) | \(.assignees // [] | join(","))"'
```

Cada item tem dois IDs: o do item no Project (`.id`, `PVTI_…`) e o do
conteúdo (`.content.id`; `DI_…` para drafts). Status e posição usam o
`PVTI_…`; título e corpo de um draft usam o `DI_…`.

## Receitas de escrita

Toda escrita abaixo só roda depois da aprovação explícita do usuário.

Criar draft no Backlog:

```bash
# gh project não tem --body-file: passe o arquivo por --body "$(cat …)"
id=$(gh project item-create 6 --owner vinicius507 --title "$TITULO" --body "$(cat "$ARQ")" --format json -q .id)
gh project item-edit --project-id "$P" --id "$id" --field-id "$STATUS" --single-select-option-id "$BACKLOG"
```

Adicionar uma issue existente ao Project:
`gh project item-add 6 --owner vinicius507 --url https://github.com/<owner>/<repo>/issues/<n> --format json -q .id`.

Editar o corpo de um draft: `gh project item-edit --id "$DI" --title "$TITULO" --body "$(cat "$ARQ")"`.

Converter draft em issue (mantém item e posição no Project):

```bash
gh api graphql -f query='mutation($i:ID!,$r:ID!){convertProjectV2DraftIssueItemToIssue(input:{itemId:$i,repositoryId:$r}){item{content{... on Issue{number url}}}}}' \
  -f i="$PVTI" -f r="$REPO_ID" --jq '.data.convertProjectV2DraftIssueItemToIssue.item.content'
```

A conversão leva o corpo do draft. Depois dela, ajuste a issue com
`gh issue edit <n> -R <repo> --body-file "$ARQ"` se o corpo mudou.

Editar issue existente: `gh issue edit <n> -R <repo> --title "$TITULO" --body-file "$ARQ"`.

Responsáveis e labels:
`gh issue edit <n> -R <repo> --add-assignee <login> --add-label enhancement,pronto`.
Antes, confira as labels do repositório com `gh label list -R <repo> --limit 100`
e aplique só as que existem. Não crie labels.

Bloqueio nativo (a issue `<n>` é bloqueada pela issue `<b>`; vale entre repositórios):

```bash
bid=$(gh api repos/<owner-b>/<repo-b>/issues/<b> --jq .id)    # ID de banco, não o número
gh api -X POST repos/<owner>/<repo>/issues/<n>/dependencies/blocked_by -F issue_id=$bid
gh api repos/<owner>/<repo>/issues/<n>/dependencies/blocked_by --jq '.[] | "\(.repository_url|split("/")[-1]) #\(.number)"'
# remover: gh api -X DELETE repos/<owner>/<repo>/issues/<n>/dependencies/blocked_by/<bid>
```

Mover de coluna:
`gh project item-edit --project-id "$P" --id "$PVTI" --field-id "$STATUS" --single-select-option-id "$TODO"`.

Reordenar: posicione o primeiro item sem `afterId` (vai para o topo) e cada
seguinte depois do anterior:

```bash
prev=""
for id in "${ORDEM[@]}"; do
  if [ -z "$prev" ]; then
    gh api graphql -f query='mutation($p:ID!,$i:ID!){updateProjectV2ItemPosition(input:{projectId:$p,itemId:$i}){clientMutationId}}' -f p="$P" -f i="$id" >/dev/null
  else
    gh api graphql -f query='mutation($p:ID!,$i:ID!,$a:ID!){updateProjectV2ItemPosition(input:{projectId:$p,itemId:$i,afterId:$a}){clientMutationId}}' -f p="$P" -f i="$id" -f a="$prev" >/dev/null
  fi
  prev=$id
done
```

## Definição de Pronto global

Copie a versão do repositório de destino sem alterar. Ela é a mesma para todos
os itens daquele lado.

Backend:

```markdown
## Definição de Pronto

- [ ] `make check` e `make test` passando no CI.
- [ ] Verificação manual descrita no PR.
- [ ] Documentação pertinente atualizada.
```

Frontend (sem CI por decisão do grupo; não peça CI):

```markdown
## Definição de Pronto

- [ ] `pnpm typecheck` e `pnpm build` passando localmente.
- [ ] Verificação manual descrita no PR.
- [ ] Documentação pertinente atualizada.
```

Item de decisão ("Definir…"):

```markdown
## Definição de Pronto

- [ ] Aprovação do grupo registrada nesta issue.
```
