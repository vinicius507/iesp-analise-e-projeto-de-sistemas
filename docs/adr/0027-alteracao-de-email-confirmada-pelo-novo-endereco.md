# Alteração de e-mail confirmada pelo novo endereço

O usuário autenticado pode alterar o e-mail das credenciais. A alteração de e-mail começa com a solicitação (`POST /api/auth/change-email`), que exige a senha atual, como a troca de senha ([ADR 0026](0026-alteracoes-da-conta-mantem-a-sessao-de-quem-alterou.md)). O novo e-mail recebe um link com o token de confirmação de e-mail. O e-mail anterior recebe só o aviso de alteração de e-mail, com o novo e-mail mascarado. O novo e-mail só vale depois da confirmação de e-mail (`POST /api/auth/confirm-email`). O OWASP recomenda confirmar a alteração nos dois endereços (Authentication Cheat Sheet, "Changing A User's Registered Email Address"). Escolhemos o token só no novo endereço e aceitamos o risco descrito abaixo.

## Consequências

- Até a confirmação, a alteração de e-mail fica aberta, e o e-mail anterior continua nas credenciais. A solicitação não emite uma nova sessão.
- Quem tem a sessão e a senha atual pode tomar a conta. Basta solicitar a alteração para um endereço próprio e confirmá-la. O aviso ao e-mail anterior é a única defesa, e aceitamos esse risco.
- O aviso orienta o usuário a trocar a senha. A troca e a redefinição de senha invalidam as alterações de e-mail abertas. Assim, o token enviado ao outro endereço deixa de valer.
- Uma solicitação para o e-mail de outra conta, ou para o próprio e-mail atual, responde `204` e não envia nada. A resposta não revela quem tem conta.
- Toda solicitação invalida as alterações de e-mail abertas do usuário, mesmo quando o novo e-mail já está em uso. Se só a solicitação válida invalidasse, o token anterior revelaria se o e-mail tem conta.
- O token vale por 30 minutos e é de uso único, como o token de recuperação.
- Outra conta pode se cadastrar com o novo e-mail antes da confirmação. Nesse caso, a confirmação responde `409` "E-mail já cadastrado." e não consome o token.
- A confirmação não autentica o usuário e não altera `senha_alterada_em`. A sessão e a renovação continuam valendo. A sessão mostra o e-mail anterior até a próxima renovação, em até 5 minutos.
- O token vai no fragmento do link (`#token=`). O navegador não envia o fragmento ao servidor do frontend, e o token não aparece no log nem no `Referer`.
- A falha de envio não muda a resposta ([ADR 0019](0019-envio-de-email-sem-garantia-de-entrega.md)). Sem o token, o usuário faz uma nova solicitação.
- Não há limite de solicitações nem de tentativas da senha atual, como na troca de senha.
- Duas solicitações ao mesmo tempo podem deixar duas alterações de e-mail abertas. Aceitamos esse risco: o usuário escolheu os dois endereços, e a confirmação de uma invalida a outra.
- O e-mail anterior não recebe aviso da conclusão.
- Não há evento de auditoria da alteração de e-mail.

## Alternativas descartadas

Confirmar nos dois endereços seguiria o OWASP. Mas exigiria dois tokens na mesma alteração, e quem perdeu o acesso ao e-mail anterior não conseguiria alterá-lo. Alterar o e-mail sem confirmação aceitaria um endereço com erro de digitação. Nesse caso, o usuário ficaria sem recuperação de senha. Responder `409` na solicitação para um e-mail em uso revelaria quem tem conta.
