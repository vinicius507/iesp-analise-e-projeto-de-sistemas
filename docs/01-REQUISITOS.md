# Arquitetura e Projeto de Sistemas

## Contexto

O dono do BA'RA Hotel, Hulk, percebeu que sua equipe de atendimento estava
sendo sobrecarregada com um grande volume de solicitações de reservas. Ele
solicitou o desenvolvimento de uma plataforma web de reservas que permita aos
hóspedes consultar acomodações, realizar reservas e efetuar pagamentos de forma
autônoma, além de oferecer ao recepcionista ferramentas para gerenciar as
reservas e o fluxo de hóspedes.

## Requisitos Funcionais

### RF-001: Catálogo de Acomodações

O sistema deve exibir um catálogo de acomodações com descrição, fotos,
capacidade e preço por diária.

### RF-002: Reserva de Acomodação

O cliente deve poder reservar acomodações selecionando datas de check-in e
check-out, com cálculo automático do valor da estadia, mediante
disponibilidade.

### RF-003: Pagamento via PIX

O cliente deve poder efetuar o pagamento da reserva via PIX.

### RF-004: Consulta de Reservas

O cliente deve poder consultar suas reservas.

### RF-005: Cadastro de Cliente

O cliente deve poder se registrar no sistema.

### RF-006: Autenticação

O cliente deve poder se autenticar no sistema.

### RF-007: Recuperação de Senha

O cliente deve poder recuperar sua senha via e-mail.

### RF-008: Confirmação de Reserva

O sistema deve enviar confirmação de reserva por e-mail ao cliente.

### RF-009: Cancelamento de Reserva

O cliente deve poder cancelar suas reservas.

### RF-010: Consulta de Reservas pelo Recepcionista

O recepcionista deve poder visualizar as reservas dos hóspedes.

### RF-011: Confirmação de Reserva pelo Recepcionista

O recepcionista deve poder confirmar reservas dos hóspedes.

### RF-012: Cancelamento de Reserva pelo Recepcionista

O recepcionista deve poder cancelar reservas dos hóspedes.

### RF-013: Check-in

O recepcionista deve poder realizar o check-in dos hóspedes.

### RF-014: Check-out

O recepcionista deve poder realizar o check-out dos hóspedes.

### RF-015: Consulta de Acomodações via Agente IA

O agente de IA deve poder informar o cliente sobre as acomodações e amenidades
do hotel.

### RF-016: Consulta de Políticas via Agente IA

O agente de IA deve poder informar o cliente sobre as políticas do hotel.

### RF-017: Guia Turístico via Agente IA

O agente de IA deve ser capaz de compartilhar com o cliente informações sobre
atrações turísticas e serviços essenciais próximos ao hotel.

### RF-018: Citação de Fontes

O agente de IA deve fornecer referências para as fontes utilizadas em suas
respostas.

### RF-019: Escalonamento Humano

O agente de IA deve poder escalar o atendimento para um atendente humano.

## Requisitos Não Funcionais

### RNF-001: Tempo de Resposta do Agente

**Tipo:** Desempenho

O agente de IA deve responder ao cliente em no máximo 5 segundos.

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

### RNF-005: Fallback de Provedor

**Tipo:** Confiabilidade

O sistema deve ter mecanismo de fallback caso o provedor de IA fique
indisponível.

### RNF-006: Escalabilidade

**Tipo:** Desempenho

O sistema deve suportar 10.000 usuários simultâneos.

### RNF-007: Auditoria e Telemetria

**Tipo:** Observabilidade

O sistema deve registrar logs para auditoria e telemetria.

### RNF-008: Internacionalização

**Tipo:** Usabilidade

O sistema deve ser localizado em Português e Inglês.

### RNF-009: Mobile First

**Tipo:** Usabilidade

A interface deve ser mobile first.

### RNF-010: Conformidade LGPD

**Tipo:** Conformidade

O sistema deve estar em conformidade com a LGPD.

### RNF-011: Expiração de Sessão do Chat

**Tipo:** Segurança

As sessões do chat com o agente de IA devem expirar após 30 minutos de
inatividade.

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
| RF-011    | Desejável  |
| RF-012    | Desejável  |
| RF-013    | Desejável  |
| RF-014    | Desejável  |
| RF-015    | Essencial  |
| RF-016    | Essencial  |
| RF-017    | Essencial  |
| RF-018    | Essencial  |
| RF-019    | Essencial  |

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
