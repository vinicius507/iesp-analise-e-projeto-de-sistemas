# Alteração de e-mail confirmada pelo novo e-mail

O usuário autenticado pode alterar o e-mail das credenciais. A alteração de e-mail começa com a solicitação (`POST /api/auth/change-email`), que exige a senha atual, como a troca de senha ([ADR 0026](0026-alteracoes-da-conta-mantem-a-sessao-de-quem-alterou.md)). O novo e-mail recebe um link com o token de confirmação de e-mail. O e-mail atual recebe só o aviso de alteração de e-mail, com o novo e-mail mascarado. O novo e-mail só vale depois da confirmação de e-mail (`POST /api/auth/confirm-email`). O OWASP recomenda confirmar a alteração nos dois e-mails (Authentication Cheat Sheet, "Changing A User's Registered Email Address"). Escolhemos o token só no novo e-mail e aceitamos o risco descrito abaixo.

## Consequências

- Até a confirmação, a alteração de e-mail fica aberta, e o e-mail atual continua nas credenciais. A solicitação não emite uma nova sessão.
- Quem tem a sessão e a senha atual pode assumir o controle da conta. Basta solicitar a alteração para um e-mail próprio e confirmá-la. O aviso ao e-mail atual é a única defesa, e aceitamos esse risco.
- O aviso orienta o usuário a trocar a senha. A troca e a redefinição de senha invalidam as alterações de e-mail abertas. Assim, o token enviado ao outro e-mail deixa de valer.
- A confirmação invalida os links de recuperação abertos. Eles foram enviados ao e-mail atual, e quem controla esse e-mail poderia redefinir a senha por até 30 minutos.
- Uma solicitação para o e-mail de outra conta, ou para o próprio e-mail atual, responde `204` e não envia nada. A resposta não revela quem tem conta.
- Toda solicitação invalida as alterações de e-mail abertas do usuário, mesmo quando o novo e-mail já está em uso. Se só a solicitação com e-mail livre invalidasse as abertas, o token anterior deixaria de valer só nesse caso. Isso revelaria quem tem conta.
- O token vale por 30 minutos e é de uso único, como o token de recuperação.
- Outra conta pode se cadastrar com o novo e-mail antes da confirmação. Nesse caso, a confirmação responde `409` "E-mail já cadastrado." e não consome o token.
- A confirmação não autentica o usuário e não altera `senha_alterada_em`. A sessão e a renovação continuam valendo. A sessão só mostra o novo e-mail na próxima renovação, em até 5 minutos.
- O token vai no fragmento do link (`#token=`). O navegador não envia o fragmento ao servidor do frontend, e o token não aparece no log nem no `Referer`.
- A falha de envio não muda a resposta ([ADR 0019](0019-envio-de-email-sem-garantia-de-entrega.md)). Sem o token, o usuário faz uma nova solicitação.
- Não há limite de solicitações nem de tentativas da senha atual, como na troca de senha.
- Todo fluxo que escreve trava primeiro a linha do usuário, e só depois as recuperações de senha e as alterações de e-mail. Sem essa ordem, a confirmação e a troca de senha ao mesmo tempo podem entrar em deadlock. O Postgres aborta uma delas, e a API responde `500`. Se ele abortar a troca de senha, o e-mail muda e a senha não. Na solicitação, a trava também recusa com `403` uma senha trocada depois da verificação da senha atual.
- O e-mail atual não recebe mensagem na confirmação de e-mail. Essa mensagem fica para a #133.
- Não há evento de auditoria da alteração de e-mail.

## Alternativas descartadas

Confirmar nos dois e-mails seguiria o OWASP. Mas exigiria dois tokens na mesma alteração, e quem perdeu o acesso ao e-mail atual não conseguiria alterá-lo. Alterar o e-mail sem confirmação aceitaria um e-mail com erro de digitação. Nesse caso, o usuário ficaria sem recuperação de senha. Responder `409` na solicitação para um e-mail em uso revelaria quem tem conta.
