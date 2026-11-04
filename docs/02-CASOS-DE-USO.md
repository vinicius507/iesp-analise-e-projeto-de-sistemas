# Casos de Uso

## Diagrama de Casos de Uso

[🔗 Link](https://mermaid.live/edit#pako:eNqFVstu2zAQ_BWCl7aAZYjUy9YhqOIGSA4Fgran1j0wEmMTkUSDktI4hj-m6CGnnIp-gX-sS4m26VhOTpJmZ5bDXT60wqnMOI5xU_GUVdy54TWblgixtJYKTXLBy5rvgS885YtUyFJUNu8rfPKCXbMZK0Ag30-xgVDG0Q6e4g_o4wrVywWP0VzmufyF1lYWru5FKi8KJnKdQX9unqROceFo8A19MtNmrxLQdq_oKjkh0aJqqR2ey6bMmFqi65zV7Faqgp0nXxL0Y4r3CDpP3gF2KWsOJn52eoQmrktgsIkDzxhNWMaqWjHlVByVclsUcLBjU8OmMUqaGiyK9DW6Z-herAvfLDgkhyqV8wOWb1g-WJBl1eQ1sCas3vzO5aytXpLKQmZs87T5xytbGhhpoAeooN6g3JP_SJsbGm6ouSwXj8C1O7sjRoYYta75DVfa162AOrZJtSMzmi0bGdnInobhHZgeG-JYl7xMeb7nWTTidjTi9uVDmazQ5eZvteDZQUmIaSgh8c51b3rTSkKPXegJbnPbEtNO4lkVnMx5eueI0uaZhhL_iCeb2iaa9pHAnuJBs9G9YMjeDDutaScJbe21zDfPelG-IjTtJdHBoLDuzYjfGrV5rt5IYppNoNkXVcryNgUvM9GuJrRgiqHLpmBlt7K0DqLdizmUkOOctTuwB6M9mN-DBT3YqAcbH2OkR0vCHizqXB-cnNuYezJCTkboyYh3MuKbysHubaGX57UJel3QOoZNIOoJ6ND2xD2oyUsw7AOjPrArPTxb4MVdY6wEaDg8QzESZZo3sNH0nHZzOwpFJiPpDe2m3QX5g16C-_UDfT-KgEU8wDMlMhzXquEDXHA4IvQnXmnVFNdzXsC-j-FV8ax5cOB6uXNSmUs1xdNyDfoFK79LWWxTKNnM5ji-ZXkFX80iYzX_JNhMsT0FxudqApdVjeOI-m0OHK_wA46JOxpSj7qhR8eeH0SuN8BLHDuUUm_okXEwgtmOCA3WA_zYDkuH42AcEBp6oU9cEIGCZwIu0c_d70D7V7D-D73tfAk)

Código-fonte: [`diagramas/01-casos-de-uso.mmd`](diagramas/01-casos-de-uso.mmd)

## Atores

- **Cliente:** Hóspede que utiliza a plataforma para consultar acomodações, realizar reservas e efetuar pagamentos.
- **Recepcionista:** Funcionário do hotel responsável por gerenciar reservas e o fluxo de hóspedes (check-in/check-out).
- **Sistema de Pagamento:** Sistema externo que processa pagamentos via PIX.
- **Serviço de E-mail:** Sistema externo responsável pelo envio de e-mails de confirmação de reserva e recuperação de senha.
- **Agente IA (Concierge):** Sistema de IA que atende o cliente via chat.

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

O cliente navega pelo catálogo de acomodações, visualizando descrições, fotos, capacidade e preços.

**Ator(es):** Cliente

**Requisitos:** RF-001

### C-005: Reservar Acomodação

O cliente seleciona uma acomodação, define as datas de check-in e check-out, e confirma a reserva mediante disponibilidade e cálculo automático do valor.

**Ator(es):** Cliente

**Requisitos:** RF-002

### C-006: Realizar Pagamento

O cliente efetua o pagamento da reserva via PIX.

**Ator(es):** Cliente, Sistema de Pagamento

**Requisitos:** RF-003

### C-007: Receber Confirmação de Reserva

Após a conclusão da reserva, o sistema envia um e-mail de confirmação ao cliente.

**Ator(es):** Cliente, Serviço de E-mail

**Requisitos:** RF-008

### C-008: Consultar Reservas

O cliente consulta suas reservas e seus respectivos status.

**Ator(es):** Cliente

**Requisitos:** RF-004

### C-009: Cancelar Reserva

O cliente cancela uma reserva existente.

**Ator(es):** Cliente

**Requisitos:** RF-009

### C-010: Consultar Reservas dos Hóspedes

O recepcionista visualiza as reservas registradas na plataforma.

**Ator(es):** Recepcionista

**Requisitos:** RF-010

### C-011: Confirmar Reserva

O recepcionista confirma uma reserva pendente.

**Ator(es):** Recepcionista

**Requisitos:** RF-011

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

### C-015: Consultar Acomodações via Agente IA

O cliente consulta informações sobre acomodações e amenidades do hotel através do agente de IA.

**Ator(es):** Cliente, Agente IA

**Requisitos:** RF-015

### C-016: Consultar Políticas do Hotel via Agente IA

O cliente consulta as políticas do hotel através do agente de IA.

**Ator(es):** Cliente, Agente IA

**Requisitos:** RF-016

### C-017: Consultar Atrações Turísticas via Agente IA

O cliente solicita informações sobre atrações turísticas e serviços próximos ao hotel através do agente de IA.

**Ator(es):** Cliente, Agente IA

**Requisitos:** RF-017

### C-018: Escalar Atendimento para Humano

O agente de IA transfere o atendimento para o recepcionista.

**Ator(es):** Agente IA, Recepcionista

**Requisitos:** RF-019
