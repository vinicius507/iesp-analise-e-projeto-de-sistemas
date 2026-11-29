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

Liste o Backlog (drafts e issues) com título, tipo e repositório. Pergunte quais
itens refinar nesta sessão. Refinar poucos itens por sessão mantém a conversa
curta. Se o usuário escolher muitos, sugira dividir.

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
  um item de decisão "Definir…" separado, que bloqueia a implementação.
- **Mudança de requisito**: registre como item próprio. Não edite `docs/`
  durante o refinamento. Se a mudança é arquitetural, sugira a skill
  `domain-modeling` para escrever um ADR.
- **Conflito com um ADR**: explicite o conflito; não o contorne em silêncio.

### 4. Escrever os rascunhos

Escreva um arquivo por item em `<scratchpad>/bodies/<slug>.md`, seguindo o
template e o guia de STE. Use a Definição de Pronto do repositório de destino,
copiada de `projeto.md`. Arquivos permitem ajustes pontuais com `edit` e
sobrevivem a um handoff se a sessão crescer.

Para cada item, registre também (num `<scratchpad>/plano.md`):

- repositório de destino;
- se é draft a converter ou issue a editar;
- bloqueios propostos (`bloqueado por`);
- labels propostas.

### 5. Revisão adversarial

Antes de mostrar os rascunhos ao usuário, rode quatro subagentes em paralelo.
Cada um lê todos os rascunhos e o `plano.md` e procura problemas sob um ponto
de vista. Peça a cada um uma lista de problemas com severidade e correção
sugerida, não elogios.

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
- o plano de publicação: repositório, labels, bloqueios e a ordem proposta da
  coluna Todo (respeitando bloqueios e a prioridade combinada);
- a pergunta sobre responsáveis de cada item. Não presuma quem pega o quê.

Ajuste e mostre de novo até o usuário aprovar.

### 7. Publicar

Com a aprovação, execute as receitas de `projeto.md`, nesta ordem:

1. Busque os IDs atuais do Project, do campo Status e dos repositórios.
2. Converta os drafts em issues no repositório de destino, ou edite as issues
   existentes. Depois da conversão, confira o número de cada issue nova e troque
   nos corpos os marcadores provisórios (ex.: `#B1`) pelos números reais.
3. Aplique responsáveis e labels que existem no repositório.
4. Registre os bloqueios nativos e confira com a listagem de `blocked_by`.
5. Mova os itens para Todo.
6. Reordene a coluna Todo.

Ao final, liste o resultado: cada issue com link, responsável, bloqueios e
posição. Se algum comando falhou, diga qual e o que ficou pendente.
