---
name: alimentar-backlog
description: Descobre as próximas entregas do Aegir Hotel comparando requisitos, casos de uso, ADRs, código do backend e do frontend com o GitHub Project 6, propõe entregas de ponta a ponta e, com aprovação do usuário, cria os itens como drafts na coluna Backlog para refinamento posterior.
disable-model-invocation: true
---

# Alimentar backlog

Ajuda o usuário a decidir o que o grupo faz em seguida e põe isso no Backlog do
Project 6 como drafts curtos. O detalhamento (Todo, critérios de aceite,
responsáveis, bloqueios) é trabalho da skill `refinar-backlog`; aqui o foco é
escolher bem o quê.

Leia antes de começar:

- [../refinar-backlog/references/projeto.md](../refinar-backlog/references/projeto.md):
  Project, repositórios, leitura do frontend e comandos `gh`.
- [../refinar-backlog/references/ste-ptbr.md](../refinar-backlog/references/ste-ptbr.md):
  regras de escrita dos títulos e descrições.
- `docs/agents/domain.md`: glossário, arquitetura e ADRs.

## Aprovação

Toda escrita no GitHub (criar draft, adicionar issue ao Project, mover) só
acontece depois que o usuário aprova aquele lote, vendo exatamente o que vai
ser criado. Leitura não precisa de aprovação.

Esta skill não cria nem edita issues em repositório: só cria drafts no Project,
adiciona ao Project issues que já existem e muda o Status para Backlog.
`projeto.md` também traz receitas de conversão e de edição de issue; elas são
da `refinar-backlog` e não se usam aqui.

O grupo não trabalha com prazo nesta etapa: não proponha datas.

## Fluxo

### 1. Mapear a cobertura

Pergunte o caminho do clone do frontend, sugerindo `../aegir-hotel`.

Use subagentes em paralelo para docs, backend e frontend. Leia o Project e as
issues direto, com os comandos de `projeto.md`. Levante:

- requisitos (`docs/01-REQUISITOS.md`) e casos de uso
  (`docs/02-CASOS-DE-USO.md`), com os ADRs que os alteram;
- o que o backend já implementa (`src/`, rotas, migrations, testes);
- o que o frontend já implementa (`front-end/` em `origin/develop`), incluindo
  telas que ainda usam dados fixos em vez da API;
- os itens do Project em todas as colunas;
- as issues abertas do repositório do Carlos (`CarlosNeto-dev/aegir-hotel`)
  que não estão no Project.

Monte uma tabela com um estado por requisito e caso de uso:

| Estado | Significado |
|---|---|
| feito | backend e frontend entregues, itens em Feito |
| em andamento | há item em Todo, Em Progresso ou Em Revisão |
| no backlog | há item só no Backlog |
| parcial | um lado pronto, outro não (ex.: API pronta, tela sem integração) |
| sem item | nada no Project cobre |

Mostre a tabela de forma compacta. Ela é a base da conversa, não o fim.

### 2. Propor entregas

Proponha de 1 a 3 entregas candidatas. Cada entrega é uma fatia que funciona de
ponta a ponta e que o grupo consegue demonstrar (ex.: "Cliente reserva uma
acomodação"). Para cada uma:

- quais RF/UC ela fecha;
- os itens que faltam, separados em backend, frontend e decisão do grupo;
- o que já existe e é aproveitado;
- o que a bloqueia (itens em andamento, decisões pendentes).

Dê sua recomendação e o porquê: o que destrava mais coisas, o que reaproveita
trabalho já feito, o que tem menos risco. O usuário escolhe a entrega.

### 3. Issues do Carlos fora do Project

Liste as issues abertas do repositório do Carlos que não estão no Project
(receita em `projeto.md`). Mostre primeiro as que tocam a entrega escolhida e
depois as demais. Para cada uma, sugira:

- **adicionar** a própria issue ao Backlog (sem criar draft);
- **vincular** a um draft novo como `Relacionada: CarlosNeto-dev/aegir-hotel#N`;
- **ignorar**.

O usuário decide cada uma. Não execute nada antes disso.

### 4. Propor os drafts

Antes de propor, confira se já existe item parecido no Project (mesmo título ou
mesmo assunto) para não duplicar. Para a entrega escolhida, proponha os drafts.
Cada draft tem:

- **Título**: verbo no infinitivo e o resultado (ex.: "Integrar o login no
  frontend", "Definir o catálogo do hotel").
- **Corpo**: uma frase com o resultado esperado, a linha `Origem: RF-00X, UC-0Y`
  e, se houver, `Relacionada: owner/repo#N`.

Não escreva Todo nem critérios de aceite: a investigação do refinamento muda
esses detalhes, e escrever antes gera retrabalho.

Tipos de item que costumam aparecer:

- **Implementação** de backend ou de frontend. Se uma funcionalidade precisa
  dos dois lados, proponha um item para cada lado.
- **Decisão do grupo**, com título "Definir…", quando a implementação depende de
  algo que o grupo precisa decidir (ex.: catálogo, regras de negócio). Alguém
  faz um rascunho e apresenta ao grupo.
- **Mudança de requisito**, quando o mapa mostra que um requisito ou caso de uso
  não vale mais ou precisa mudar. O item registra a mudança. Não edite `docs/`
  nesta sessão; se a mudança for arquitetural, sugira a skill `domain-modeling`.

Mostre num único bloco os drafts numerados e as issues do Carlos marcadas como
"adicionar", e peça aprovação. Ajuste até o usuário aprovar.

### 5. Criar

Com a aprovação, use as receitas de
[projeto.md](../refinar-backlog/references/projeto.md):

1. Busque os IDs atuais do Project e do campo Status.
2. Liste o Project de novo e pule drafts cujo título já existe (evita duplicar
   numa nova tentativa). Crie os demais e mova para Backlog.
3. Adicione ao Project as issues do Carlos marcadas como "adicionar" e mova
   para Backlog.

Se um comando falhar, pare, mostre o que foi criado e o que falta, e peça
aprovação para retomar. Ao final, liste o que foi criado e sugira rodar `/refinar-backlog` com esses
itens.
