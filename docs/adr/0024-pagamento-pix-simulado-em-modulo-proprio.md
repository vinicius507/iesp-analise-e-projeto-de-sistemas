# Pagamento PIX simulado em módulo próprio

O pagamento da reserva é um PIX simulado, sem prestador de pagamento (RF-003). Decidimos criar o módulo `pagamentos`, dono das tabelas `cobrancas` e `pagamentos_pix`: só os repositories dele escrevem nelas. A confirmação, porém, muda três tabelas na mesma transação: o PIX fica `CONFIRMADO`, a cobrança fica `PAGA` e a reserva fica `CONFIRMADA`. Por isso, `reservas` coordena todo caso de uso que muda o status da reserva. O `ReservasService` abre a transação, trava a reserva e chama o `PagamentosService`, o serviço público de `pagamentos`. Esse serviço escreve só nas tabelas do módulo, não abre transação e não importa `reservas`. É a primeira escrita entre módulos prevista no [ADR 0005](0005-fronteiras-modulares-e-transacoes.md), na forma do contrato de leitura do [ADR 0022](0022-leitura-do-catalogo-por-servico-publico.md).

## Consequências

- Ordem das travas em todo fluxo: primeiro a linha da reserva, depois a cobrança e o PIX. Na confirmação, o caso de uso acha a reserva pelo token sem travar nada e só então trava a reserva, para que dois fluxos concorrentes não travem as mesmas linhas em ordens diferentes.
- O token do link é a credencial da confirmação. A rota `POST /api/pagamentos/pix/confirmar` não exige sessão, uma exceção ao [ADR 0002](0002-autenticacao-exclusiva-por-cookies.md): quem lê o QR code com o celular nem sempre tem sessão nele. O token vem no corpo de um `POST`, e não num `GET` do link, porque um `GET` não muda estado e pode ser repetido por pré-carregamentos do navegador. O link abre a página prevista no frontend, que envia o `POST` quando o cliente confirma.
- O token tem 256 bits (`secrets.token_urlsafe(32)`) e é o próprio `txid` do PIX. Ele vale 30 minutos e serve para uma só confirmação. Enquanto vale, gerar o PIX de novo devolve o mesmo link, para que o cliente veja sempre o mesmo QR code.
- A API não tem rotina de expiração. O vencimento é verificado quando o token é usado: na confirmação, um PIX vencido responde 409 e não é alterado; na geração, o PIX `PENDENTE` vencido é marcado `EXPIRADO` antes de criar o novo, porque um índice único aceita um só PIX `PENDENTE` por cobrança. Por isso, um PIX vencido pode continuar `PENDENTE` no banco até a próxima geração.
- A confirmação abre a transação como `sistema`, e o trigger do [ADR 0017](0017-auditoria-de-reserva-por-trigger.md) grava o evento `CONFIRMADA` com `ator_usuario_id` nulo.
- `pagamentos/router.py` não tem prefixo: a geração fica sob `/reservas/{reserva_id}/pix`, e a confirmação, sob `/pagamentos`. As duas rotas chamam o `ReservasService`.

## Alternativas descartadas

Escrever em `cobrancas` e `pagamentos_pix` pelo repository de `reservas` evitaria o serviço público, mas acoplaria `reservas` ao schema dos pagamentos e quebraria o ADR 0005. Deixar `pagamentos` mudar o status da reserva inverteria a dependência e faria dois módulos escreverem em `reservas`.

Uma rotina periódica de expiração manteria os status em dia no banco, mas nenhum caso de uso lê um PIX sem o token, e o processo não tem agendador.
