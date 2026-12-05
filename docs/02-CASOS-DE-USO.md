# Casos de Uso

## Diagrama de Casos de Uso

[🔗 Link](https://mermaid.live/edit#pako:eNqFVUtz0zAQ_isan2AGd_xImsSHDiFkKAdmMuUG5qBam0TUljx6QEun_70rW0kUYsMlsXa_79uXvH6OKskgKkhkNVRUQ3wPhpaCEFoZqciq5iAMnAx3UEFbcSm4DnFf8QgN3dAdbZAg35SRNxEG5Gguo7fk_TMxTy0UZC_rWv4mL4EKqF-8kuuG8topuGNpkwRm0smsY-f4j8adNFxQHxxF-jNh8pDjCN8p6CeH-CCtYFQ9kU1NDd1K1dDl-tPnO_K9jE4msoQdV-RWGsCUfvQChKySJMWoqxj_C7KijGqjqIo1EBGmcERnHp0VZGkNNolX_4LnHp4XbhS2BRTHvon9GWriURNMQQpta4OoFTVdM9Na7rp-LivZSEb7Drvf7RR0KDP1MlMXTOM0UOWCBLkMOdeec-04tOZ_kBPO_wiceeCsqwTuQblctxx7eybuMvXRQ_rc0-dhiR53VsTCAxduHKKC-oQLYGnSw9JkSA-vjya3XYty3QI7a1PqR5hmlxFc8iEvpPlRpnnQqdUeqoeYixDnh5lOLnDSmhDoK02x0vVjy1WQxgYE617kEzzzFWdY8QaUlsJrL1uqut5jLTzsUeZvdoY3e_nTatehjYItBPC-MY6BEfsHv0NIHN90r8eALRuwTQZs0wHbfMC2uLRlyYAt7TM8W2oHjXzMkyajnmzUM642GfNko3EOebvXrTP9vX69M--dwVb1jtmAowsWLs9DgotjsCm5urohBeGiqi3ebBf_mMeFa3bk5d4Jj7jg2GngOKgLD44zekeineIMP0tGWcBTA7gVOkP07JhlZPbQ4G0u8FEBs48xbuyHuJK1VGVUihen0VLxTcrmJKOk3e3xuKW1dmfbMmrgI6c7RQMYMI5fki_-w9h9IF9eAUIJLzw)

Código-fonte: [`diagramas/01-casos-de-uso.mmd`](diagramas/01-casos-de-uso.mmd)

## Atores

- **Cliente:** Hóspede que utiliza a plataforma para consultar acomodações, realizar reservas e efetuar pagamentos.
- **Recepcionista:** Funcionário do hotel responsável por gerenciar reservas e o fluxo de hóspedes (check-in/check-out).
- **Sistema de Pagamento:** Sistema externo que processa pagamentos via PIX.
- **Serviço de E-mail:** Sistema externo responsável pelo envio de e-mails de confirmação de reserva e recuperação de senha.
- **Rotina do Sistema:** Processo automático da plataforma que executa ações agendadas, sem intervenção de pessoa.

## Casos de Uso

### C-001: Cadastrar-se no Sistema

O cliente se registra na plataforma.

**Ator(es):** Cliente

**Requisitos:** RF-005

### C-002: Autenticar-se no Sistema

O cliente faz login na plataforma.

**Ator(es):** Cliente

**Requisitos:** RF-006

### C-003: Recuperar Senha

O usuário, seja qual for o perfil, solicita a recuperação de senha, e o sistema envia um e-mail com instruções para redefinição.

**Ator(es):** Cliente, Recepcionista, Serviço de E-mail

**Requisitos:** RF-007

### C-004: Consultar Catálogo de Acomodações

O cliente navega pelo catálogo de acomodações, visualizando a descrição, a foto, a capacidade e o preço de cada tipo de acomodação. A consulta ao catálogo não exige autenticação.

**Ator(es):** Cliente

**Requisitos:** RF-001

### C-005: Reservar Acomodação

O cliente escolhe um tipo de acomodação, as datas de check-in e check-out e a quantidade de hóspedes. O sistema escolhe uma acomodação livre do tipo no período, calcula automaticamente o valor da estadia e cria a reserva pendente.

**Ator(es):** Cliente

**Requisitos:** RF-002

### C-006: Realizar Pagamento

O cliente efetua o pagamento da reserva via PIX. Só o pagamento confirmado leva a reserva para `CONFIRMADA`.

**Ator(es):** Cliente, Sistema de Pagamento

**Requisitos:** RF-003

### C-007: Receber Confirmação de Reserva

Após a conclusão da reserva, o sistema envia um e-mail de confirmação ao cliente.

**Ator(es):** Cliente, Serviço de E-mail

**Requisitos:** RF-008

### C-008: Consultar Reservas

O cliente consulta suas reservas e seus respectivos status, inclusive as canceladas, da mais recente para a mais antiga, em páginas.

No painel da conta, o cliente vê a próxima estadia: a reserva `PENDENTE` ou `CONFIRMADA` com o check-in mais próximo, de hoje em diante, no fuso do hotel.

**Ator(es):** Cliente

**Requisitos:** RF-004

### C-009: Cancelar Reserva

O cliente cancela uma reserva `PENDENTE` a qualquer momento, ou uma reserva `CONFIRMADA` até o prazo de cancelamento, 72 horas antes do horário de check-in. Reservas `CANCELADA`, `CHECK_IN_REALIZADO` e `CHECK_OUT_REALIZADO` não são canceladas. O cancelamento libera o período da acomodação para novas reservas. O cancelamento de uma reserva `CONFIRMADA` gera reembolso do valor total.

**Ator(es):** Cliente

**Requisitos:** RF-009

### C-010: Consultar Reservas dos Hóspedes

O recepcionista visualiza as reservas registradas na plataforma.

**Ator(es):** Recepcionista

**Requisitos:** RF-010

### C-012: Cancelar Reserva de Hóspede

O recepcionista cancela a reserva de um hóspede.

**Ator(es):** Recepcionista

**Requisitos:** RF-012

### C-013: Realizar Check-in

O recepcionista registra a entrada do hóspede no hotel.

**Ator(es):** Recepcionista

**Requisitos:** RF-013

### C-014: Realizar Check-out

O recepcionista registra a saída do hóspede do hotel.

**Ator(es):** Recepcionista

**Requisitos:** RF-014

### C-019: Expirar Reserva Pendente

A rotina do sistema cancela a reserva pendente há 72 horas, junto com sua cobrança e seu pagamento PIX em aberto.

**Ator(es):** Rotina do Sistema

**Requisitos:** RF-020

### C-020: Personalizar Aparência

O usuário escolhe uma imagem pronta do hotel para o avatar ou para a capa. Ele também pode enviar uma imagem para cada um. Ele escreve uma frase sobre si. Uma imagem enviada substitui a anterior do mesmo tipo. Voltar ao padrão apaga a escolha. Cliente e Recepcionista personalizam a própria aparência. Ninguém vê as imagens enviadas por outro usuário.

**Ator(es):** Cliente, Recepcionista

**Requisitos:** RF-021

### C-021: Ajustar Preferências

O usuário consulta e altera suas preferências: tema, cursor, efeito de toque, foco, fonte, tamanho do texto, alto contraste, foco reforçado, rodapé e formato das fotos. Só as preferências enviadas mudam, e uma preferência apagada volta a seguir o aparelho. Cliente e Recepcionista ajustam as próprias preferências.

**Ator(es):** Cliente, Recepcionista

**Requisitos:** RF-022
