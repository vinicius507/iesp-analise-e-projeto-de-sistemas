# Propriedade modular dos dados com transação coordenada

Organizamos o backend em fatias verticais, não em pastas globais por camada: cada módulo é proprietário de seus modelos e das alterações de seus dados, enquanto PostgreSQL, base, metadata e histórico de migrations são compartilhados. Para operações que exijam atomicidade entre etapas ou módulos, o caso de uso coordenador delimita uma única transação; repositories podem fazer `flush`, mas não commits independentes.

## Trade-off e consequências

- O banco compartilhado permite FKs e atomicidade sem introduzir coordenação distribuída, mas não oferece isolamento físico entre módulos. As fronteiras são convenções de código, ainda sem fiscalização automatizada.
- Modelos e repositories são internos. Integrações devem usar contratos explícitos sem expor ORM, preferindo referências por ID a relacionamentos ORM entre módulos. Isso limita o acesso direto conveniente a dados alheios para preservar a responsabilidade por regras e alterações.
- Centralizar a transação evita confirmar parcialmente um caso de uso, ao custo de exigir composição das etapas participantes pelo coordenador. A dependência de sessão não faz commit automático; o serviço deverá tratar também falhas na confirmação.
- Alterar a propriedade dos dados depois de estabelecer integrações, FKs e transações tem custo relevante. Ainda assim, não fixamos o mapa completo de módulos, fachadas obrigatórias, interfaces, Unit of Work ou eventos antes do primeiro caso concreto.

## Escopo e referências

Identidade é responsável pelo ciclo de vida de Usuário; autenticação é uma de suas capacidades. Cliente e Recepcionista seguem o [glossário](../../GLOSSARY.md). A forma dos contratos entre módulos permanece aberta até o primeiro caso concreto de integração.

Consulte as [fronteiras dos módulos](../04-ARQUITETURA-BACKEND.md#identidade-e-fronteiras-dos-módulos), as [transações](../04-ARQUITETURA-BACKEND.md#erros-e-transações) e as pendências do [modelo lógico](../03-MODELO-LOGICO.md).
