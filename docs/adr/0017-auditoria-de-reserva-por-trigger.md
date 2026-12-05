# Auditoria de reserva por trigger, com contexto obrigatório

> **Nota:** o recepcionista saiu do domínio ([ADR 0025](0025-sem-perfil-na-sessao.md)); a alternativa descartada valeria do mesmo jeito para a ação de um cliente. A decisão continua válida.

Criar uma reserva ou mudar seu status gera um evento de auditoria por trigger em `reservas`, na mesma transação da escrita. O registro não depende de cada caso de uso lembrar de gravá-lo, inclusive quando o status muda por um fluxo automático, como a confirmação de um pagamento. O trigger vê a linha alterada, mas não quem a alterou, então o caso de uso informa o ator com `TransactionService.begin(ator=...)`. Esse método grava `app.ator` com `set_config(nome, valor, true)`, que vale só para a transação: o UUID do usuário, ou `sistema` para ações automáticas, que grava `ator_usuario_id` nulo.

## Consequências

- Sem contexto, o trigger levanta exceção e a escrita é desfeita. Um esquecimento vira erro visível, não um evento atribuído ao sistema por engano. Por isso, toda escrita em `reservas`, inclusive em testes, precisa informar o contexto.
- A ação fica em `eventos_auditoria_reserva`, não em `eventos_auditoria`, porque seus valores dependem do tipo de evento. Ela recebe `CRIADA` na criação e o novo status nas mudanças de status; um `UPDATE` que não muda o status não gera evento.
- `acao_evento_reserva` precisa acompanhar `status_reserva`: um status novo sem a ação correspondente faz o trigger falhar, e um teste compara os dois enums. `PENDENTE` fica de fora porque só existe como estado inicial, então voltar uma reserva para ele também falha.
- Listar ações de tipos diferentes exige um `JOIN` com cada especialização.
- A regra do [ADR 0014](0014-migrations-em-sql-e-tabelas-geradas.md) sobre `atualizado_em` não muda: esse campo continua sendo definido pelo repository.
- A função e os triggers vivem na migration e não aparecem em `core/tables.py`. Quem lê só o repository não vê essa escrita, por isso [ARQUITETURA.md](../ARQUITETURA.md#persistência) registra a regra.
- `TRUNCATE` não dispara os triggers, e a limpeza entre testes não precisa de contexto.

## Alternativas descartadas

Gravar o evento no service da reserva dispensaria o `set_config` e deixaria a escrita visível no código, mas um caso de uso poderia omitir o registro sem que nada falhasse. Tornar o contexto opcional evitaria erros, mas um esquecimento registraria a ação de um recepcionista como ação do sistema.

Um `correlacao_id` obrigatório relacionaria as ações de um mesmo fluxo, mas nenhum caso de uso o consome: cada ação altera uma única reserva, e `reserva_id` já reconstrói o histórico. Vale reconsiderá-lo se uma ação passar a alterar várias reservas ou se o agente de IA passar a alterá-las.
