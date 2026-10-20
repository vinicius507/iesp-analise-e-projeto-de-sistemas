# Rastreador de issues: GitHub

Issues e especificações deste projeto ficam no GitHub:
`vinicius507/iesp-analise-e-projeto-de-sistemas`.

Use a CLI `gh` para operar o rastreador. Escreva títulos, descrições
e comentários em português brasileiro.

## Convenções

- Criar: `gh issue create --title "..." --body-file <arquivo>`.
  Para textos multilinha, use um arquivo ou heredoc.
- Ler: `gh issue view <numero> --comments`.
  Consulte também as labels com
  `gh issue view <numero> --json labels`.
- Listar: `gh issue list --state open --json number,title,body,labels,comments`.
  Use filtros de estado e label conforme necessário.
- Comentar: `gh issue comment <numero> --body "..."`.
- Aplicar label: `gh issue edit <numero> --add-label "..."`.
- Remover label: `gh issue edit <numero> --remove-label "..."`.
- Fechar: `gh issue close <numero> --comment "..."`.

Use o mapeamento de `docs/agents/triage-labels.md`.
Dentro do clone, `gh` identifica o repositório pelo remote Git.

## Pull requests como entrada para triagem

**PRs as a request surface: no.**

## Instruções usadas pelas skills

- “Publicar no rastreador”: criar uma issue no GitHub.
- “Buscar o ticket relevante”: executar
  `gh issue view <numero> --comments`.

## Operações do wayfinder

- Mapa: uma issue com a label `wayfinder:map`, contendo notas,
  decisões tomadas e dúvidas em aberto.
- Tickets filhos: vincular como sub-issues do mapa usando `gh api`.
  Se esse recurso não estiver disponível, usar uma lista de tarefas
  no mapa e incluir `Parte de #<mapa>` no início de cada ticket.
- Tipos: usar as labels técnicas `wayfinder:research`,
  `wayfinder:prototype`, `wayfinder:grilling` e `wayfinder:task`.
- Bloqueios: preferir dependências nativas do GitHub. Para registrar:
  `gh api --method POST repos/<owner>/<repo>/issues/<filho>/dependencies/blocked_by -F issue_id=<id-do-bloqueador>`.
  Obter o ID de banco, não o número da issue, com
  `gh api repos/<owner>/<repo>/issues/<numero> --jq .id`.
  Se dependências não estiverem disponíveis, registrar
  `Bloqueado por: #<numero>` no início do ticket.
- Próximo ticket: selecionar o primeiro filho aberto na ordem do
  mapa que não tenha responsável nem bloqueadores abertos.
- Assumir: `gh issue edit <numero> --add-assignee @me`.
  Essa é a primeira escrita da sessão de execução do ticket.
- Resolver: comentar o resultado, fechar o ticket e acrescentar
  um resumo com link às decisões do mapa.
