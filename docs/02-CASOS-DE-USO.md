# Casos de Uso

## Diagrama de Casos de Uso

[🔗 Link](https://mermaid.live/edit#pako:eNp9VUtv2zAM_iuETxswF7bzanwolmXBusOAoL1t3kG1mUSrLRl6bOmK_vdRttooiL1LYpEfP5If9XiOSllhlENkNZZMY_yAhhUCgJVGKljXHIXBk-EOS2xLLgXXIe4e1W9eyk3DeP2uiLplYZMEFxIqhE3sHEX0Hj4-g3lqMYeDrGv5B14Camm4YPdEjA0jkn4NlQRvG4l3DPrJIT5JKyqmnmBbM8N2UjVstfny9Q5-FNHJBCvccwW30iCV9LMnAFgnSUpZ1zH957BmFdNGMRVrBBGW8IbOPDrLYWUNycTL_8EnHj7JnYi2RSIn3cThDDX1qCmVIIW2tSHUmplOzLSW-07PVSkbWbFeYfe7m6EOaWaeZuaSaZoGsVwE4USGMXMfM3cxrOZ_KWbL9qyh1s6ACw9cdJ3gAypX646TtmfkrlKfPQy_9uHXYYsed9bE0gOXbhyixPqEC2Bp0sPSZIiPto-G206iiW6xOpMp9SNMs8sMrvgwLgzzo0wngVLrA5aPMRchzg8znV7gpDUh0HeaUqebY8tVUMYWRdUdwRM88x1n1PEWlZbCc69apjrtqRceapT5nZ3Rzl79stoptFW4wwDeC-MiKGP_4U8_xPFNdzwGbNmAbTpgmw3Yrgdsy0tblgzY0r7Cs-volWMy5kmTUU826hlnm455stE8r3W7KjtTeHF6x2LA0fGF9-NrDcs3vhlcXd1ADlyUtaXN6060d80vXYugjt6JR7rDqtNMaRYXHppY9AGiveIVvRlGWaRVg3TwO0P07CKLyBywoQ2b06fCyh5jupQf41LWUhVRIV4cR8vEdymbE42Sdn-g5Y7V2q1tWzGDnznbKxbAsOL0WHzzr1b3er38A3nrDUk)

Código-fonte: [`diagramas/01-casos-de-uso.mmd`](diagramas/01-casos-de-uso.mmd)

## Atores

- **Cliente:** Hóspede que utiliza a plataforma para consultar acomodações, realizar reservas e efetuar pagamentos.
- **Recepcionista:** Funcionário do hotel responsável por gerenciar reservas e o fluxo de hóspedes (check-in/check-out).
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
