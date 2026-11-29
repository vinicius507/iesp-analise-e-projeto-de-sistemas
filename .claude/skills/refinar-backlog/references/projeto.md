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

Pergunte o caminho do clone e sugira `../aegir-hotel`. Converta para caminho
absoluto antes de usar ou passar a subagentes: o diretório de trabalho do shell
pode mudar entre chamadas.

O clone pode ter trabalho em andamento: não faça checkout, pull nem stash nele.
Rode sempre o `fetch` antes de ler. Sem ele, `origin/develop` local pode estar
dias atrás e a leitura conclui coisas erradas (ex.: um script `pnpm` que "não
existe"). Leia a partir de `origin/develop`:

```bash
FE=$(realpath "$(git rev-parse --show-toplevel)/../aegir-hotel")   # ou o caminho informado
git -C "$FE" fetch origin develop
git -C "$FE" ls-tree -r --name-only origin/develop -- front-end/app | head
git -C "$FE" grep -n "AuthProvider" origin/develop -- front-end
git -C "$FE" show origin/develop:front-end/app/_shared/lib/data/places.ts
```

Se o caminho não existir, não tiver `origin/develop` ou o `fetch` falhar, avise
o usuário e faça um clone raso no scratchpad da sessão (o diretório temporário
indicado no ambiente; sem ele, `mktemp -d`):
`git clone --depth 1 --branch develop https://github.com/CarlosNeto-dev/aegir-hotel.git "$SCRATCH/fe"`.

## Descobrir IDs

Cada chamada do shell começa sem as variáveis da anterior. Cole este bloco no
início de toda chamada que escreve no Project:

```bash
P=$(gh project view 6 --owner vinicius507 --format json -q .id)
FIELDS=$(gh project field-list 6 --owner vinicius507 --format json)
STATUS=$(jq -r '.fields[] | select(.name=="Status") | .id' <<<"$FIELDS")
opt(){ jq -r --arg n "$1" '.fields[] | select(.name=="Status") | .options[] | select(.name==$n) | .id' <<<"$FIELDS"; }
BACKLOG=$(opt Backlog); TODO=$(opt Todo)
REPO_BACK=$(gh api graphql -f query='{repository(owner:"vinicius507",name:"iesp-analise-e-projeto-de-sistemas"){id}}' -q .data.repository.id)
REPO_FRONT=$(gh api graphql -f query='{repository(owner:"CarlosNeto-dev",name:"aegir-hotel"){id}}' -q .data.repository.id)
```

## Listar itens

```bash
gh project item-list 6 --owner vinicius507 --limit 500 --format json | jq -r '.items[]
  | "\(.id) | \(.status // "sem status") | \(.content.type) | \(.content.repository // "draft") #\(.content.number // "-") | \(.title) | \(.assignees // [] | join(","))"'
```

Cada item tem dois IDs: o do item no Project (`.id`, `PVTI_…`), usado para
status, posição e conversão; e, só em drafts, o do conteúdo (`.content.id`,
`DI_…`), usado para editar título e corpo. Issues não trazem `.content.id`
no `item-list`.

Issues do repositório do frontend fora do Project (compara pela URL):

```bash
NO_PROJECT=$(gh project item-list 6 --owner vinicius507 --limit 500 --format json | jq '[.items[].content.url // empty]')
gh issue list -R CarlosNeto-dev/aegir-hotel --state open --limit 200 --json number,title,url,assignees \
  | jq -r --argjson p "$NO_PROJECT" '.[] | select(.url as $u | $p | index($u) | not) | "#\(.number) | \(.title) | \([.assignees[].login] | join(","))"'
```

## Receitas de escrita

Toda escrita abaixo só roda depois da aprovação explícita do usuário. Se um
comando falhar, pare: mostre o que já foi aplicado e o que falta, e peça
aprovação para retomar. Antes de retomar, releia o estado (status, corpo,
`blocked_by`, labels) e pule o que já está aplicado.

Criar draft (e pôr no Backlog). `gh project` não tem `--body-file`:

```bash
id=$(gh project item-create 6 --owner vinicius507 --title "$TITULO" --body "$(cat "$ARQ")" --format json -q .id)
gh project item-edit --project-id "$P" --id "$id" --field-id "$STATUS" --single-select-option-id "$BACKLOG"
```

Adicionar uma issue existente ao Project e pôr no Backlog:

```bash
URL=https://github.com/<owner>/<repo>/issues/<n>
gh project item-add 6 --owner vinicius507 --url "$URL"
gh project item-edit 6 --owner vinicius507 --url "$URL" --field Status --value Backlog
```

Converter draft em issue (mantém item e posição no Project; `$PVTI` é o `.id`
do item, `$REPO_ID` é `$REPO_BACK` ou `$REPO_FRONT`):

```bash
gh api graphql -f query='mutation($i:ID!,$r:ID!){convertProjectV2DraftIssueItemToIssue(input:{itemId:$i,repositoryId:$r}){item{content{... on Issue{number url}}}}}' \
  -f i="$PVTI" -f r="$REPO_ID" --jq '.data.convertProjectV2DraftIssueItemToIssue.item.content'
```

A issue nasce com o corpo curto do draft. Depois de converter todos os itens
do lote, troque os marcadores provisórios (`#B1`…) pelos números reais nos
arquivos e sempre grave o corpo final:

```bash
grep -n '#B[0-9]' "$ARQ" && { echo "marcador sobrando em $ARQ"; exit 1; }
gh issue edit <n> -R <owner>/<repo> --title "$TITULO" --body-file "$ARQ"
```

Responsável e labels, em comandos separados (uma label inexistente faz o
comando inteiro falhar). Se o responsável não for colaborador do repositório,
o comando falha: avise e siga.

```bash
gh issue edit <n> -R <owner>/<repo> --add-assignee <login>
gh issue edit <n> -R <owner>/<repo> --add-label <label1>,<label2>
```

Labels por repositório (confira com `gh label list -R <repo> --limit 100`; não
crie labels):

| Tipo de item | Backend | Frontend |
|---|---|---|
| Implementação | `enhancement`, `pronto` | `enhancement` |
| Correção | `bug`, `pronto` | `bug` |
| Documentação | `documentation`, `pronto` | `documentation` |
| Decisão ("Definir…") | `pronto` | — |

Bloqueio nativo: a issue `<n>` é bloqueada pela issue `<b>`, que pode estar no
outro repositório. Liste antes e só registre o que falta:

```bash
gh api repos/<owner>/<repo>/issues/<n>/dependencies/blocked_by --jq '.[] | "\(.repository_url|split("/")[-1]) #\(.number)"'
bid=$(gh api repos/<owner-b>/<repo-b>/issues/<b> --jq .id)    # ID de banco, não o número
gh api -X POST repos/<owner>/<repo>/issues/<n>/dependencies/blocked_by -F issue_id=$bid
# remover: gh api -X DELETE repos/<owner>/<repo>/issues/<n>/dependencies/blocked_by/<bid>
```

Mover uma issue para Todo:
`gh project item-edit 6 --owner vinicius507 --url "$URL" --field Status --value Todo`.
Para um item pelo ID:
`gh project item-edit --project-id "$P" --id "$PVTI" --field-id "$STATUS" --single-select-option-id "$TODO"`.

Reordenar: `ORDEM` contém **todos** os itens da coluna Todo (os que já estavam
e os novos), na ordem aprovada. O primeiro vai para o topo, sem `afterId`, e
cada seguinte entra depois do anterior. Com só os novos, eles ficariam acima
dos antigos sem ninguém ter aprovado isso.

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

Frontend (sem CI por decisão do grupo; não peça CI). `pnpm test` fica de fora
de propósito: o grupo não exige testes no frontend por enquanto.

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
