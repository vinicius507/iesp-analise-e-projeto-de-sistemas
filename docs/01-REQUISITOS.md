# Arquitetura e Projeto de Sistemas

## Contexto

O dono do Aegir Hotel, percebeu que sua equipe de atendimento estava sendo
sobrecarregada com um grande volume de solicitações de reservas. Ele solicitou
o desenvolvimento de uma plataforma web de reservas que permita aos hóspedes
consultar acomodações, realizar reservas e efetuar pagamentos de forma
autônoma, além de oferecer ao recepcionista ferramentas para gerenciar as
reservas e o fluxo de hóspedes.

## Requisitos Funcionais

### RF-001: Catálogo de Acomodações

O sistema deve exibir um catálogo de acomodações com descrição, uma foto,
capacidade e preço por diária de cada tipo de acomodação.

### RF-002: Reserva de Acomodação

O cliente deve poder reservar uma acomodação escolhendo um tipo de acomodação,
as datas de check-in e check-out e a quantidade de hóspedes. O sistema escolhe
uma acomodação livre do tipo no período e calcula automaticamente o valor da
estadia.

### RF-003: Pagamento via PIX

O cliente deve poder efetuar o pagamento da reserva via PIX.

- O pagamento é simulado: não há prestador de pagamento real.
- O cliente gera o PIX de uma reserva `PENDENTE`. O sistema mostra um QR code,
  o link do QR code e o valor total.
- O link abre uma página do site com o botão de confirmar o pagamento. A página
  não exige sessão: o token do link é a credencial.
- O token vale 30 minutos. Depois disso, o cliente gera um PIX novo.
- Enquanto o token vale, gerar o PIX de novo mostra o mesmo QR code.
- A confirmação marca a cobrança como `PAGA`, o pagamento PIX como
  `CONFIRMADO` e a reserva como `CONFIRMADA`.
- O reembolso (RF-009) também é simulado: ele marca a cobrança como
  `REEMBOLSADA`, e nenhum valor é transferido.

Só o pagamento confirmado leva a reserva para `CONFIRMADA`.

### RF-004: Consulta de Reservas

O cliente deve poder consultar suas reservas.

### RF-005: Cadastro de Cliente

O cliente deve poder se registrar no sistema.

### RF-006: Autenticação

O cliente deve poder se autenticar no sistema.

### RF-007: Recuperação de Senha

Qualquer usuário, seja qual for o perfil, deve poder recuperar sua senha via e-mail.

### RF-008: Confirmação de Reserva

O sistema deve enviar confirmação de reserva por e-mail ao cliente.

### RF-009: Cancelamento de Reserva

O cliente deve poder cancelar suas reservas, conforme o status:

- Reserva `PENDENTE`: a qualquer momento.
- Reserva `CONFIRMADA`: até o prazo de cancelamento, 72 horas antes do
  horário de check-in (RF-013). Depois desse prazo, só o recepcionista cancela
  a reserva (RF-012).
- Reservas `CANCELADA`, `CHECK_IN_REALIZADO` e `CHECK_OUT_REALIZADO` não são
  canceladas.

O reembolso segue o status:

- Quando o cliente cancela uma reserva `CONFIRMADA` até o prazo de
  cancelamento, o cancelamento gera reembolso do valor total.
- Uma reserva `PENDENTE` não tem pagamento confirmado. O cancelamento dela não
  gera reembolso.

### RF-010: Consulta de Reservas pelo Recepcionista

O recepcionista deve poder visualizar as reservas dos hóspedes.

### RF-012: Cancelamento de Reserva pelo Recepcionista

O recepcionista deve poder cancelar reservas dos hóspedes.

### RF-013: Check-in

O recepcionista deve poder realizar o check-in dos hóspedes.

O horário de check-in é às 14h da data de check-in, no fuso `Europe/Athens`.

### RF-014: Check-out

O recepcionista deve poder realizar o check-out dos hóspedes.

### RF-020: Expiração de Reserva Pendente

O sistema deve cancelar automaticamente a reserva com status pendente 72 horas
após sua criação, liberando a acomodação.

### RF-021: Aparência do Usuário

O usuário deve poder escolher o avatar e a capa entre as imagens prontas do
hotel ou as imagens enviadas por ele. Ele também deve poder escrever uma frase
sobre si. Só ele vê as imagens que enviou.

### RF-022: Preferências do Usuário

O usuário deve ter suas preferências de exibição e de acessibilidade do site
guardadas na conta, para encontrá-las em qualquer aparelho. As escolhas de
desempenho continuam no aparelho.

## Requisitos Não Funcionais

### RNF-002: Dados Reais

**Tipo:** Confiabilidade

O sistema deve utilizar dados reais para basear suas informações.

### RNF-003: Privacidade de Dados

**Tipo:** Segurança

O sistema deve restringir o acesso a dados pessoais conforme o princípio do
menor privilégio.

### RNF-004: Alta Disponibilidade

**Tipo:** Disponibilidade

O sistema deve estar disponível 99,9% do tempo em um período de 365 dias.

### RNF-006: Escalabilidade

**Tipo:** Desempenho

O sistema deve suportar 10.000 usuários simultâneos.

### RNF-007: Auditoria e Telemetria

**Tipo:** Observabilidade

O sistema deve registrar logs para auditoria e telemetria.

### RNF-008: Mobile First

**Tipo:** Usabilidade

A interface deve ser mobile first.

### RNF-009: Conformidade LGPD

**Tipo:** Conformidade

O sistema deve estar em conformidade com a LGPD.

## Priorização

| Requisito | Prioridade |
| --------- | ---------- |
| RF-001    | Importante |
| RF-002    | Importante |
| RF-003    | Importante |
| RF-004    | Importante |
| RF-005    | Importante |
| RF-006    | Importante |
| RF-007    | Desejável  |
| RF-008    | Desejável  |
| RF-009    | Desejável  |
| RF-010    | Desejável  |
| RF-012    | Desejável  |
| RF-013    | Desejável  |
| RF-014    | Desejável  |
| RF-020    | Desejável  |
| RF-021    | Desejável  |
| RF-022    | Desejável  |

**Legenda:**

- **Importante:** Um requisito que realmente é fundamental para o sistema, sem
  o qual o sistema não pode ser dado como “completo”, ou “apto para produção”.
  São requisitos que se não são implementados impedem uma implantação ou a
  conclusão do sistema. São compulsórios, não sendo possível aplicar soluções de
  contorno ou paliativos para eles.
- **Desejável:** Um requisito que deve ser parte do escopo, mas não bloqueia o
  sistema a entrar em produção. É como se o sistema ficasse com uma “pendência”
  de escopo, criando débito técnico, que será atendido em momento oportuno. Sem
  um requisito desejável, o sistema poderá rodar, funcionar, ser utilizado. Um
  requisito priorizado com desejável pode ser postergado para pós-implantação, ou
  ser atendido temporariamente por soluções de contorno ou paliativos.
- **Essencial:** Um requisito que não é indispensável para o sistema estar
  completo para entrar em produção. Também não é algo que, deverá ser feito
  obrigatoriamente. Sem um requisito essencial o sistema deve funcionar de
  maneira satisfatória, atendendo completamente seu objetivo. Por ser algo que
  não precisa ser feito para que o sistema esteja completo, é a menor das
  prioridades, e deve ser postergado para, se for possível, ser viabilizado no
  futuro.
