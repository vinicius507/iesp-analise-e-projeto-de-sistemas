# Arquitetura e Projeto de Sistemas

## Contexto

O dono do BA'RA Hotel, Hulk, percebeu que sua equipe de atendimento estava sendo afogada com um grande volume de atendimentos. Ele solicitou o desenvolvimento de um agente de IA concierge com objetivo de otimizar o processo de reserva das acomodações para auxiliar a equipe de atendimento.

## Requisitos Funcionais

### RF-001: Consulta de Acomodações

O agente deve poder informar ao cliente sobre as amenidades e acomodações do hotel.

### RF-002: Reserva de Acomodações

O agente pode reservar acomodações para o cliente mediante quantidade de hóspedes e disponibilidade.

### RF-003: Pagamento via Chat

O sistema deve permitir o pagamento do cliente através do chat.

### RF-004: Guia Turístico

O agente deve ser capaz de compartilhar com o cliente informações sobre atrações turísticas e serviços essenciais próximos ao hotel.

### RF-005: Citação de Fontes

O agente deverá fornecer referências bibliográficas para suas fontes (e.g. mostrar descrição de acomodação referenciada na resposta).

### RF-006: Destaque na Página

O agente deverá ter a autonomia de fazer marcações para o cliente acompanhar a sua navegação (i.e. highlight na landing page).

### RF-007: Gestão de Reservas

O agente deve poder gerenciar reservas do usuário.

### RF-008: Cadastro de Cliente

O cliente deve poder se registrar no sistema.

### RF-009: Autenticação

O cliente deve poder se autenticar no sistema.

### RF-010: Pagamento PIX

O cliente deve poder pagar no PIX.

### RF-011: Escalonamento Humano

O agente pode escalar o atendimento para um atendente humano.

### RF-012: Recuperação de Senha

O cliente pode recuperar sua senha usando o seu e-mail.

### RF-013: Políticas do Hotel

O agente deve poder informar o cliente sobre políticas do hotel.

### RF-014: Gestão de Reservas

O agente deve poder gerenciar reservas do usuário.

## Requisitos Não Funcionais

### RNF-001: Tempo de Resposta

**Tipo:** Desempenho

O agente deve responder o usuário dentro de um período de no máximo 5 segundos.

### RNF-002: Dados Reais

**Tipo:** Confiabilidade

O agente deve utilizar dados reais para basear suas respostas.

### RNF-003: Privacidade de Dados

**Tipo:** Segurança

O agente não deve ter acesso aos dados pessoais dos clientes.

### RNF-004: Alta Disponibilidade

**Tipo:** Disponibilidade

O sistema deve estar disponível 99,9% do tempo em um período de 365 dias.

### RNF-005: Fallback de Provedor

**Tipo:** Confiabilidade

O sistema deve ter mecanismo de fallback caso o provedor fique indisponível.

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

O sistema deve estar conforme a LGPD.

### RNF-011: Expiração de Sessão do Chat

**Tipo:** Segurança

As sessões do chat devem expirar após um período de inatividade de 30 minutos.

## Priorização

| Requisito | Prioridade |
| --------- | ---------- |
| RF-001    | Importante |
| RF-002    | Importante |
| RF-003    | Importante |
| RF-004    | Desejável  |
| RF-005    | Desejável  |
| RF-006    | Essencial  |
| RF-007    | Importante |
| RF-008    | Importante |
| RF-009    | Importante |
| RF-010    | Importante |
| RF-011    | Importante |
| RF-012    | Importante |
| RF-013    | Importante |
| RF-014    | Importante |
