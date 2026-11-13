# Envio de e-mail sem garantia de entrega

O `EmailService` envia e-mails de texto simples com o `smtplib` da biblioteca padrão, em uma tarefa de `BackgroundTasks` agendada depois do commit, com timeout. Se o envio falhar, a falha fica só no log, sem reenvio nem outbox. Preferimos não adicionar fila nem dependência ao escopo acadêmico: o único uso atual, a recuperação de senha, tolera a perda, porque o usuário pode solicitar de novo e o token não entregue expira sozinho.

## Consequências

- O `EmailService` é genérico e fica em `core/`, sem conhecer módulos. Quem decide se e quando enviar é o caso de uso, e o texto de cada mensagem pertence ao módulo que a envia. A confirmação de reserva (RF-008) pode reutilizá-lo, mas precisa reavaliar esta decisão se a perda da mensagem deixar de ser aceitável.
- Uma falha de envio não altera a resposta da requisição, já enviada ao cliente. Um e-mail pode se perder quando o processo termina antes da tarefa ou quando o servidor SMTP está indisponível, e o usuário não fica sabendo.
- O log registra só o tipo da exceção. As exceções do `smtplib` podem carregar os destinatários, e a mensagem pode carregar um token; nenhum dos dois pode ir para o log.
- A tarefa não usa a sessão de banco da requisição, que já terá sido encerrada.
- `SMTP_HOST`, `SMTP_PORT` e `EMAIL_REMETENTE` têm valores padrão para o Mailpit do Compose. **O envio não tem autenticação nem TLS:** antes de uma implantação real, é preciso complementá-lo e configurar um servidor próprio.
- Os testes substituem o `EmailService` por `dependency_overrides`. A entrega com sucesso é verificada manualmente no Mailpit, para a suíte não depender de mais um serviço.

## Alternativas descartadas

Enviar dentro da requisição tornaria a falha visível, mas revelaria na resposta e no tempo de resposta se o e-mail está cadastrado, além de prender a requisição ao servidor SMTP. Uma outbox com reenvio garantiria a entrega, ao custo de uma tabela e de um processo a mais, e vale reconsiderá-la se um e-mail passar a ser indispensável para o fluxo. Uma biblioteca SMTP assíncrona acrescentaria uma dependência sem benefício, pois a tarefa já roda fora do laço de eventos.
