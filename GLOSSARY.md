# Aegir Hotel

Vocabulário do domínio de reservas e atendimento do hotel, extraído dos requisitos e do diagrama de classes. As extensões propostas para conhecimento e citações estão identificadas abaixo.

## Identidade

**Usuário**:
Pessoa cadastrada no sistema, com credenciais de acesso. Cada usuário tem um único perfil: Cliente ou Recepcionista.

**Perfil**:
Papel de um usuário no hotel, que determina as ações que ele pode realizar: Cliente ou Recepcionista. Um perfil não acumula as ações de outro.
_Evitar_: Role, Papel, Tipo de usuário.

**Credenciais**:
E-mail e senha que comprovam a identidade de um usuário.

**Senha**:
Segredo das credenciais de um usuário, conhecido apenas por ele.

**Cadastro**:
Criação de um usuário a partir de seu nome e de suas credenciais.
_Evitar_: Registro.

**Autenticação**:
Comprovação da identidade de um usuário por meio de suas credenciais.
_Evitar_: Login como termo de domínio.

**Sessão**:
Acesso de um usuário, comprovado por autenticação e válido por tempo limitado. Leva os dados do usuário como eram no momento da emissão; a renovação emite uma nova sessão com os dados atuais.
_Evitar_: Usuário autenticado.

**Renovação**:
Emissão de uma nova sessão com os dados atuais do usuário, sem nova autenticação. É recusada quando a senha foi redefinida depois da autenticação que originou a sessão.
_Evitar_: Refresh como termo de domínio.

**Recuperação de senha**:
Processo em que um usuário que não consegue se autenticar comprova o controle do seu e-mail para definir uma nova senha.
_Evitar_: Password reset.

**Redefinição de senha**:
Etapa final da recuperação de senha, em que a nova senha substitui a anterior.

**Token de recuperação**:
Comprovante de uso único e prazo limitado, enviado ao e-mail do usuário, que autoriza a redefinição de senha.

## Reservas e estadia

**Cliente**:
Pessoa cadastrada que solicita reservas e participa de conversas com o atendimento.

**Recepcionista**:
Funcionário que gerencia reservas, registra entradas e saídas e assume atendimentos escalados. É criado por comando administrativo, não pelo cadastro público de usuários.

**Tipo de acomodação**:
Categoria que reúne descrição, capacidade, diária de catálogo, fotos e amenidades de acomodações com as mesmas características.

**Acomodação**:
Unidade física do hotel, identificada por um número e pertencente a um tipo de acomodação.
_Evitar_: Tipo de acomodação como sinônimo de unidade física.

**Reserva**:
Solicitação de um cliente para ocupar uma acomodação durante um período de estadia.

**Diária contratada**:
Preço por noite acordado na reserva, preservado mesmo quando a diária de catálogo muda. É uma explicitação proposta para manter o valor histórico da contratação.

**Amenidade**:
Comodidade oferecida por um tipo de acomodação, como ar-condicionado ou acesso à internet.

**Evento de auditoria**:
Registro de uma ação realizada por um ator.

**Ator**:
Quem realizou a ação registrada em um evento de auditoria: um usuário ou o sistema. Uma ação só é do sistema quando nenhuma pessoa a realizou diretamente.

## Cobrança e pagamento

**Cobrança**:
Valor devido ao hotel por uma reserva. Cada reserva tem no máximo uma cobrança, que continua a mesma a cada nova tentativa de pagamento.
_Evitar_: Pagamento como sinônimo de cobrança.

**Pagamento**:
Tentativa de quitar uma cobrança, atualmente realizada exclusivamente por PIX. Pode expirar ou ser cancelada sem que nenhum dinheiro tenha sido transferido.

**Pagamento PIX**:
Pagamento feito por meio de um código PIX com validade.
_Evitar_: Cobrança PIX.

## Atendimento e conhecimento

**Conversa**:
Atendimento de um cliente, inicialmente conduzido pelo agente de IA e passível de transferência a um recepcionista.

**Mensagem**:
Conteúdo enviado por um cliente, agente de IA ou recepcionista em uma conversa.

**Fonte de conhecimento**:
Origem identificável das informações sobre o hotel, suas políticas ou os arredores. Conceito proposto para dar sustentação às referências exigidas nas respostas.

**Documento de conhecimento**:
Conteúdo coletado de uma fonte em determinado instante, preservado como evidência do atendimento. Uma nova coleta pode substituir seu uso em novas respostas sem alterar o conteúdo anteriormente citado.

**Fragmento de conhecimento**:
Trecho de um documento que pode fundamentar uma resposta do agente. Conceito proposto para identificar precisamente a evidência utilizada.

**Citação**:
Vínculo entre uma resposta do agente e um fragmento que a fundamentou, permitindo identificar a origem e o conteúdo coletado que foi consultado.
