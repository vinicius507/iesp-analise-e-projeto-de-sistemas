# Exclusão de conta encerra o acesso e mantém a identidade do hóspede, coordenada pelo módulo conta

O usuário autenticado pode excluir a própria conta (`POST /api/conta/excluir`), com a senha atual, como na troca de senha ([ADR 0026](0026-alteracoes-da-conta-mantem-a-sessao-de-quem-alterou.md)). A exclusão de conta encerra o acesso, mas não é anonimização. A linha de `usuarios` fica, marcada com `excluido_em`, e o hotel mantém o nome, o e-mail e o histórico: reservas, cobranças, PIX e eventos de auditoria. Saem a senha, a aparência, as imagens enviadas, as preferências, as recuperações de senha e as alterações de e-mail.

A exclusão muda dados de quatro módulos. O `ReservasService` já depende do `IdentidadeService`, e a identidade chamar reservas inverteria essa dependência. Por isso, o caso de uso fica num módulo novo, `conta`, só coordenador e sem tabela. O `ContaService` abre a transação e chama o serviço público de cada módulo, que muda só os próprios dados ([ADR 0005](0005-fronteiras-modulares-e-transacoes.md)).

## Consequências

- A conta excluída não autentica e não renova a sessão. A recuperação de senha responde `204` e não envia nada. Nenhuma leitura da identidade devolve a conta excluída.
- O índice único de e-mail passa a valer só para as contas não excluídas. O mesmo e-mail pode fazer um novo cadastro, com um novo `id`. Cruze os dados sempre pelo `id`, nunca pelo e-mail.
- O downgrade da migration `0013_exclusao_conta` recria o índice completo. Ele falha quando uma conta excluída e uma conta nova têm o mesmo e-mail.
- O downgrade também apaga `excluido_em` e reativa as contas excluídas. A senha continua desconhecida, mas `POST /api/auth/forgot-password` volta a enviar a recuperação de senha a essas contas.
- A senha vira o Argon2 de um segredo aleatório, que ninguém conhece. A exclusão não altera `senha_alterada_em`.
- Toda reserva `PENDENTE` é cancelada, com a cobrança e o PIX, de qualquer data. O prazo de cancelamento não vale para ela. O evento de auditoria registra o próprio usuário como ator ([ADR 0017](0017-auditoria-de-reserva-por-trigger.md)).
- O PIX é simulado e não transfere dinheiro, então o cancelamento não faz estorno ([ADR 0024](0024-pagamento-pix-simulado-em-modulo-proprio.md)). Com um prestador real, um PIX pago depois do cancelamento exige estorno.
- Uma reserva paga por vir bloqueia a exclusão com `409`, e nada é cancelado. A reserva com check-in hoje ainda bloqueia. Quem está hospedado agora pode excluir a conta.
- A mensagem do `409` cita a reserva paga por vir mais próxima. Depois do prazo de cancelamento, ela diz que a exclusão da conta é possível a partir do dia seguinte ao check-in.
- O access token já emitido vale até expirar, em até 5 minutos ([ADR 0001](0001-autenticacao-jwt-stateless.md)). As rotas que escrevem usam `SessaoAtiva`, que recusa com `401` a sessão de uma conta excluída. As rotas que só leem aceitam a sessão até ela expirar.
- A exclusão trava a linha do usuário com `FOR UPDATE`. Os fluxos que escrevem dados do usuário travam a mesma linha antes com `FOR KEY SHARE`, por `IdentidadeService.exigir_ativo`. Assim, uma escrita e a exclusão ao mesmo tempo correm uma depois da outra.
- O `FOR KEY SHARE` só conflita com o `FOR UPDATE`. A alteração de nome e a troca de senha, que usam `FOR NO KEY UPDATE`, não esperam a criação de uma reserva, e ela não espera por elas.
- A ordem dos locks é: usuário, reservas por `id`, cobrança, PIX, aparência, preferências, recuperações de senha e alterações de e-mail. Sem essa ordem, o cancelamento de uma reserva e a exclusão ao mesmo tempo entram em deadlock.
- Em `POST /api/conta/excluir`, a conta ativa é conferida três vezes: pela `SessaoAtiva`, por `conferir_senha` e por `travar_para_exclusao`. É uma defesa em camadas. As duas primeiras devolvem o `401` antes do Argon2, e só o lock dentro da transação garante o resultado. Nas rotas de reservas, aparência e preferências, a `SessaoAtiva` e o `exigir_ativo` do service também repetem a conferência. O custo é uma transação a mais em cada escrita.
- Se a confirmação do pagamento vence a corrida, a exclusão responde `409`. Se a exclusão vence, o pagamento responde `409` "A reserva não está pendente.".
- O e-mail da conta recebe a despedida depois do commit, com as reservas canceladas. A falha de envio não desfaz a exclusão ([ADR 0019](0019-envio-de-email-sem-garantia-de-entrega.md)).
- Quem tem a sessão e a senha atual pode excluir a conta. O e-mail da conta só recebe a despedida, como o aviso da alteração de e-mail ([ADR 0027](0027-alteracao-de-email-confirmada-pelo-novo-email.md)).
- Não há limite de tentativas da senha atual, como na troca de senha e na alteração de e-mail.
- O nome e o e-mail ficam em claro no banco e nos backups. Não há expurgo automático. A base legal e o prazo de retenção não foram verificados. São uma decisão em aberto, fora desta ADR, sem issue própria.

## Alternativas descartadas

Apagar a linha de `usuarios` exigiria apagar ou anonimizar as reservas, as cobranças e a auditoria, que o hotel precisa manter. Anonimizar o nome e o e-mail perderia o contato do hóspede para uma estadia já paga. Colocar a exclusão na identidade faria a identidade depender de reservas, aparência e preferências, e criaria um ciclo com reservas. Cancelar as reservas pagas na exclusão contornaria o prazo de cancelamento e o reembolso.
