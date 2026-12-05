# Leitura do catálogo por serviço público

Primeiro contrato entre módulos, previsto no [ADR 0005](0005-fronteiras-modulares-e-transacoes.md): a solicitação de reserva precisa do tipo de acomodação, da capacidade, da diária de catálogo e das acomodações do tipo, dados do módulo `catalogo`. Decidimos que `catalogo` expõe o `CatalogoService`, em `catalogo/service.py`, um serviço só de leitura que devolve objetos de domínio do catálogo (`TipoAcomodacao`, `Acomodacao`). `reservas` o recebe por `Depends` ([ADR 0004](0004-composicao-por-dependencias-de-classe.md)) e não importa repositories nem tabelas do catálogo. Preferimos manter a regra do ADR 0005 a ganhar uma consulta única, porque o catálogo continua sendo o único lugar que conhece seu schema.

## Consequências

- Achar a acomodação livre leva três consultas na mesma transação: o tipo pelo código, as acomodações do tipo e, no repository de `reservas`, as acomodações do tipo que já têm reserva não cancelada no período. A escolha da acomodação livre é feita no caso de uso.
- O serviço não abre transação: as consultas correm na sessão do pedido, dentro da transação de quem chama. Assim a leitura do catálogo e a gravação da reserva ficam num só `TransactionService.begin`.
- A ordem das acomodações faz parte do contrato: por número, em ordem de bytes (`COLLATE "C"`), para não depender da collation do banco.
- A reserva expõe um resumo próprio do tipo (`TipoAcomodacaoReservado`: código, nome e foto), não o `TipoAcomodacao` do catálogo, para que a saída de `reservas` não mude com o catálogo.
- Outro módulo que precise ler o catálogo acrescenta métodos ao `CatalogoService`, não consulta as tabelas dele.

## Alternativas descartadas

Ler as tabelas do catálogo no repository de `reservas` acharia a acomodação livre numa consulta só, mas acoplaria `reservas` ao schema do catálogo e exigiria alterar o ADR 0005.
