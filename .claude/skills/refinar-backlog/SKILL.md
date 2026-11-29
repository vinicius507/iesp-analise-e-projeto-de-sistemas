---
name: refinar-backlog
description: Refina itens da coluna Backlog do GitHub Project 6 (Aegir Hotel) até ficarem prontos para execução, investigando backend e frontend, escrevendo issues no template do grupo em STE PT-BR, com revisão adversarial por subagentes, e publicando com responsáveis, labels, bloqueios nativos, coluna Todo e ordenação aprovados pelo usuário.
disable-model-invocation: true
---

# Refinar backlog

Transforma itens do Backlog do Project 6 em tarefas que qualquer pessoa do grupo
pega e executa sem precisar perguntar nada. O resultado de cada item é uma issue
no repositório certo, no [template](references/template-issue.md), com
responsável, labels, bloqueios e posição na coluna Todo.

O grupo tem pouco tempo e várias pessoas com experiência diferente. Por isso a
issue precisa ser simples, concreta e verificável. Ela não é um documento de
design.

Leia antes de começar:

- [references/projeto.md](references/projeto.md): IDs, repositórios, comandos
  `gh` e a Definição de Pronto global.
- [references/template-issue.md](references/template-issue.md): formato da issue.
- [references/ste-ptbr.md](references/ste-ptbr.md): regras de escrita.
- `docs/agents/domain.md`: glossário, arquitetura e ADRs.

## Aprovação

Toda escrita no GitHub (criar ou editar issue, converter draft, atribuir, aplicar
label, registrar bloqueio, mover ou reordenar) só acontece depois que o usuário
aprova aquele lote. Ao pedir aprovação, mostre exatamente o que vai mudar. Leitura
não precisa de aprovação.

## Fluxo

### 1. Escolher os itens

Liste o Backlog (drafts e issues) com título, tipo e repositório, e a coluna
Todo atual (a ordenação do fim inclui os itens dela). Pergunte quais itens
refinar nesta sessão. Refinar poucos itens por sessão mantém a conversa curta.
Se o usuário escolher muitos, sugira dividir.

Pergunte também o caminho do clone do frontend, sugerindo `../aegir-hotel`
(ver `projeto.md`).

### 2. Investigar

Para cada item, descubra o que já existe e o que falta. Use subagentes em
paralelo, um por item ou por lado (backend/frontend), e peça a cada um um
relatório curto com caminhos de arquivo e trechos relevantes:

- Backend: código em `src/`, migrations, testes, `docs/01-REQUISITOS.md`,
  `docs/02-CASOS-DE-USO.md`, ADRs, `GLOSSARY.md` e contratos da API.
- Frontend: `front-end/` em `origin/develop` do clone, sem mexer no working tree.
- Issues relacionadas, nos dois repositórios, abertas ou fechadas, inclusive as
  do Carlos que tratam do mesmo assunto.
- Dependências: o que precisa existir antes (rota da API, cliente HTTP,
  decisão do grupo) e quem depende deste item.

Verifique fatos em vez de supor. Exemplos: se uma rota existe, qual o `path`
de um cookie, se um campo existe no formulário.

### 3. Perguntar

Junte as decisões que só o usuário pode tomar e pergunte todas de uma vez,
numeradas, cada uma com a sua recomendação:

```
❓ **Q1** - **<título>**: <contexto e opções>

➡️ <recomendação>
```

Escreva a pergunta de modo que "Sim" aceite a recomendação. O usuário responde
em lote ("Q1 - Sim, Q2 - …"). Repita rodadas até não sobrar decisão aberta.

Situações comuns:

- **Item que mexe nos dois lados**: proponha dividir em uma issue de backend e
  outra de frontend, com bloqueio entre elas.
- **Decisão escondida dentro do item** (ex.: quais acomodações existem): proponha
  um item de decisão "Definir…" separado, que bloqueia a implementação. Itens de
  decisão vão para o repositório do backend, salvo outra escolha do usuário.
- **Mudança de requisito**: registre como item próprio. Não edite `docs/`
  durante o refinamento. Se a mudança é arquitetural, sugira a skill
  `domain-modeling` para escrever um ADR.
- **Conflito com um ADR**: explicite o conflito; não o contorne em silêncio.

### 4. Escrever os rascunhos

Use o scratchpad da sessão (o diretório temporário indicado no ambiente; sem
ele, `mktemp -d`). Escreva um arquivo por item em `<scratchpad>/bodies/<slug>.md`,
seguindo o template e o guia de STE. Use a Definição de Pronto do repositório
de destino, copiada de `projeto.md`. Arquivos permitem ajustes pontuais e
sobrevivem a um handoff se a sessão crescer.

Itens que surgiram no refinamento (divisão, "Definir…", mudança de requisito)
ainda não têm número. Para citá-los em `Depende de`, use marcadores
provisórios (`#B1`, `#B2`…).

Registre em `<scratchpad>/plano.md`, para cada item:

- título, arquivo do rascunho e `Origem`;
- ação: `converter` (draft existente), `editar` (issue existente) ou `novo`
  (criar draft e converter);
- IDs: `PVTI_…` e, se draft, `DI_…`;
- repositório de destino;
- labels propostas (tabela em `projeto.md`);
- bloqueios (`bloqueado por`), com o marcador quando o bloqueador ainda não
  tem número;
- responsável (vazio até o usuário decidir).

### 5. Revisão adversarial

Antes de mostrar os rascunhos ao usuário, rode quatro subagentes em paralelo.
Passe a cada um os caminhos absolutos dos rascunhos, do `plano.md`, deste
repositório e do clone do frontend, e a regra: somente leitura, nada de escrita
no GitHub. Cada um procura problemas sob um ponto de vista e devolve uma lista
com severidade e correção sugerida, sem elogios.

1. **Viabilidade técnica**: os passos batem com o código real? Rotas, arquivos,
   campos e comandos existem? Falta algum passo para o critério de aceite passar?
2. **Requisitos e casos de uso**: o item cumpre os RF/UC de origem? Contradiz
   algum ADR ou o glossário?
3. **Dependências e bloqueios**: o grafo de bloqueios está certo e sem ciclos?
   Falta algum bloqueio? A ordem proposta respeita os bloqueios?
4. **Simplicidade e escopo**: há passo ou critério que não precisa existir agora?
   O texto segue o STE? Um integrante iniciante do grupo entenderia?

Aplique as correções sem ambiguidade. O que depender de decisão vira pergunta na
próxima etapa.

### 6. Aprovar

Mostre ao usuário, num único bloco:

- cada rascunho completo, já corrigido;
- os pontos que a revisão não resolveu, como perguntas numeradas;
- o plano de publicação: repositório, labels e bloqueios de cada item;
- a ordem proposta para a coluna Todo inteira (itens que já estavam e os
  novos). Um bloqueador vem antes do que ele bloqueia; entre itens livres,
  sugira primeiro o que destrava mais trabalho e pergunte se o usuário quer
  outra prioridade;
- a pergunta sobre responsáveis de cada item. Não presuma quem pega o quê.

Ajuste e mostre de novo até o usuário aprovar.

### 7. Publicar

Com a aprovação, execute as receitas de `projeto.md`, nesta ordem:

1. Busque os IDs atuais e releia cada item. Se algum saiu do Backlog, já foi
   convertido ou teve o corpo alterado por outra pessoa, mostre isso ao usuário
   antes de escrever.
2. Itens `novo`: crie o draft e converta. Itens `converter`: converta.
   Anote o número de cada issue criada no `plano.md`.
3. Troque os marcadores provisórios pelos números reais e grave o corpo final de
   todas as issues do lote com `gh issue edit --body-file`. A conversão leva só
   o corpo curto do draft, então esta etapa nunca é opcional.
4. Aplique responsáveis e labels.
5. Registre os bloqueios nativos que ainda não existem e confira a listagem.
6. Mova os itens para Todo.
7. Reordene a coluna Todo inteira.

Se um comando falhar, pare e siga a regra de falha de `projeto.md`: mostre o
que já foi aplicado e o que falta, e peça aprovação para retomar.

Ao final, liste o resultado: cada issue com link, responsável, bloqueios e
posição.
