# Casos de Uso

## Diagrama de Casos de Uso

[🔗 Link](https://mermaid.live/edit#pako:eNp9VE2PmzAQ_SsjTq1UVoR8c1iVplHbQ6Uoe2vpwQsT4tbYyNht0ij_fcdgLUShvQDz5s2bD8a-BLkqMEggsA3mrMHwGQ3LJADLjdKwERylwR54Qv2b52pbMS7eZEFrZjaKcKmgQNiGzpEFb-H9Bcy5xgSOSgj1B669xl4ZLtkTbwxWjEQ6GwoFHvtHvFNozo7xQVlZMH2GnWCGHZSuWLr99GUP37OghyDFkmv4rAxSST86AYBNFE0o6yakdwIbVrDGaKbDBkEOS3hlx54dJ5BaQ_Pg-f_oU0-fJrDH3NZI4jQ3ebxhzTxrRiUo2VhhiLVhph3mRKiynWeaq0oVrJuwex7m2Axl5l5m7pI19DdI5S4Ip2oYs_AxCxfDBP9LMTtWsopauyEuPXHZdoLPqF2tB06zvRF3lfrsw_CVD18NW_S8mybWnrh2v0PmKHregDbxtAnRtqea654FO5RFu6g9PY46ehwl5NaNkr7VtGa6LZxS8WGC2K9FTGuR_rSNK3en8YADele3i6CM3Yc_IxCGj-1ujWDxCDYdwWYj2HwEW41g63ssjkawia-aKmih4Yn2juWIw7luDq7Xm6xf9ebw8PAICXCZC0sr4VbNuxb3ruWgjs6JJzpcRT8v6unOQ50H7yAoNS_o1jLaIlkV0ka2QHBxkVlgjljRMiT0qbGwp5Bui19hroTSWZDJq9OomfymVNXLaGXLI5kHJhpn27pgBj9yVmo2oGHB6Rb76u_N9v68vgBKhZi3)

Código-fonte: [`diagramas/01-casos-de-uso.mmd`](diagramas/01-casos-de-uso.mmd)

## Atores

- **Cliente:** Hóspede que utiliza a plataforma para consultar acomodações, realizar reservas e efetuar pagamentos.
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

O cliente solicita a recuperação de senha, e o sistema envia um e-mail com instruções para redefinição.

**Ator(es):** Cliente, Serviço de E-mail

**Requisitos:** RF-007

### C-004: Consultar Catálogo de Acomodações

O cliente navega pelo catálogo de acomodações, visualizando a descrição, a foto, a capacidade e o preço de cada tipo de acomodação. A consulta ao catálogo não exige autenticação.

**Ator(es):** Cliente

**Requisitos:** RF-001

### C-005: Reservar Acomodação

O cliente escolhe um tipo de acomodação, as datas de check-in e check-out e a quantidade de hóspedes. O sistema escolhe uma acomodação livre do tipo no período, calcula automaticamente o valor da estadia e cria a reserva pendente.

Antes de escolher as datas, o cliente vê, sem sessão, as datas de check-in possíveis do tipo e o check-out máximo de cada uma.

**Ator(es):** Cliente

**Requisitos:** RF-002

### C-006: Realizar Pagamento

O cliente paga uma reserva `PENDENTE` via PIX simulado. Só o pagamento confirmado leva a reserva para `CONFIRMADA`.

**Fluxo principal:**

1. O cliente gera o PIX da reserva.
2. O sistema mostra o QR code, o link do QR code e o valor total. O link vale 30 minutos; enquanto vale, gerar o PIX de novo mostra o mesmo QR code.
3. O cliente lê o QR code com o celular e abre o link, sem precisar de sessão.
4. O cliente confirma o pagamento.
5. O sistema marca a cobrança como `PAGA`, o pagamento PIX como `CONFIRMADO` e a reserva como `CONFIRMADA`.

**Fluxos alternativos:**

- **Link inválido:** o token do link não existe. O sistema informa que o link é inválido e não confirma o pagamento.
- **Link expirado:** o token passou dos 30 minutos. O sistema informa que o link expirou e não confirma o pagamento. O cliente gera um PIX novo.
- **Reserva que já não está `PENDENTE`:** a reserva foi confirmada ou cancelada. O sistema informa o status da reserva e não confirma o pagamento.

**Ator(es):** Cliente

**Requisitos:** RF-003

### C-007: Receber Confirmação de Reserva

Quando o pagamento confirma a reserva, o sistema envia ao cliente um e-mail com os dados da reserva, o horário de check-in e o prazo de cancelamento. O e-mail não tem link. A falha do envio não desfaz a confirmação.

**Ator(es):** Cliente, Serviço de E-mail

**Requisitos:** RF-008

### C-008: Consultar Reservas

O cliente consulta suas reservas e seus respectivos status, inclusive as canceladas, da mais recente para a mais antiga, em páginas.

No painel da conta, o cliente vê a próxima estadia: a reserva `PENDENTE` ou `CONFIRMADA` com o check-in mais próximo, de hoje em diante, no fuso do hotel.

**Ator(es):** Cliente

**Requisitos:** RF-004

### C-009: Cancelar Reserva

O cliente cancela uma reserva `PENDENTE` a qualquer momento, ou uma reserva `CONFIRMADA` até o prazo de cancelamento, 72 horas antes do horário de check-in. Reserva `CANCELADA` não é cancelada. Depois do prazo de cancelamento, ninguém cancela a reserva. O cancelamento libera o período da acomodação para novas reservas. O cancelamento de uma reserva `PENDENTE` cancela também a cobrança e o pagamento PIX em aberto. O cancelamento de uma reserva `CONFIRMADA` gera reembolso do valor total.

**Ator(es):** Cliente

**Requisitos:** RF-009

### C-019: Expirar Reserva Pendente

A rotina do sistema cancela a reserva `PENDENTE` cujo prazo de expiração venceu (72 horas após a criação ou no horário de check-in, o que vier primeiro, com mínimo de 30 minutos), junto com sua cobrança e seu pagamento PIX em aberto.

**Ator(es):** Rotina do Sistema

**Requisitos:** RF-020

### C-020: Personalizar Aparência

O usuário escolhe uma imagem pronta do hotel para o avatar ou para a capa. Ele também pode enviar uma imagem para cada um. Ele escreve uma frase sobre si. Uma imagem enviada substitui a anterior do mesmo tipo. Voltar ao padrão apaga a escolha. O cliente personaliza a própria aparência. Ninguém vê as imagens enviadas por outro usuário.

**Ator(es):** Cliente

**Requisitos:** RF-021

### C-021: Ajustar Preferências

O usuário consulta e altera suas preferências: tema, cursor, efeito de toque, foco, fonte, tamanho do texto, alto contraste, foco reforçado, rodapé e formato das fotos. Só as preferências enviadas mudam, e uma preferência apagada volta a seguir o aparelho.

**Ator(es):** Cliente

**Requisitos:** RF-022
