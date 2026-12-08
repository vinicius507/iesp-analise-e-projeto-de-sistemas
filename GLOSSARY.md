# Aegir Hotel

Vocabulário do domínio de reservas do hotel, extraído dos requisitos e do diagrama de classes.

## Identidade

**Usuário**:
Pessoa cadastrada no sistema, com credenciais de acesso.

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
Emissão de uma nova sessão com os dados atuais do usuário, sem nova autenticação. É recusada quando a senha foi redefinida ou trocada depois da autenticação que originou a sessão.
_Evitar_: Refresh como termo de domínio.

**Recuperação de senha**:
Processo em que um usuário que não consegue se autenticar comprova o controle do seu e-mail para definir uma nova senha.
_Evitar_: Password reset.

**Redefinição de senha**:
Etapa final da recuperação de senha, em que a nova senha substitui a anterior.

**Token de recuperação**:
Comprovante de uso único e prazo limitado, enviado ao e-mail do usuário, que autoriza a redefinição de senha.

**Troca de senha**:
Substituição da senha por um usuário autenticado, que comprova a senha atual. A sessão de quem trocou continua; as outras sessões não são renovadas.
_Evitar_: Redefinição de senha, que é a etapa final da recuperação.

**Senha atual**:
Senha que o usuário tem no momento de uma troca de senha, de uma alteração de e-mail ou de uma exclusão de conta, informada para comprová-la.

**Alteração de nome**:
Substituição do nome por um usuário autenticado. A sessão de quem alterou já mostra o nome novo; as outras o recebem na próxima renovação.

**Alteração de e-mail**:
Substituição do e-mail das credenciais por um usuário autenticado. Começa com a solicitação e termina com a confirmação de e-mail. A solicitação é a etapa inicial, em que o usuário informa o novo e-mail e comprova a senha atual. Aberta é a alteração de e-mail ainda não confirmada; enquanto ela está aberta, o e-mail atual continua valendo. Toda solicitação invalida as alterações de e-mail abertas do usuário.
_Evitar_: Mudança de e-mail, Troca de e-mail, Pedido de alteração de e-mail, Alteração de e-mail pendente.

**E-mail atual**:
E-mail que o usuário tem nas credenciais no momento de uma alteração de e-mail. Continua valendo até a confirmação de e-mail.
_Evitar_: E-mail anterior.

**Confirmação de e-mail**:
Etapa final da alteração de e-mail, em que o novo e-mail substitui o e-mail atual. Não autentica o usuário.

**Token de confirmação de e-mail**:
Comprovante de uso único e prazo limitado, enviado ao novo e-mail na solicitação, que autoriza a confirmação de e-mail.

**Aviso de alteração de e-mail**:
Mensagem enviada ao e-mail atual na solicitação, com o novo e-mail mascarado. Não autoriza nada: orienta quem não fez a solicitação a trocar a senha.

**Conta**:
Cadastro de um usuário no site, com as credenciais, a aparência e as preferências. O histórico de reservas é do hotel, não da conta.

**Exclusão de conta**:
Exclusão, pelo próprio usuário autenticado, da sua conta. Ele comprova a senha atual. Substitui a senha pela senha descartada, apaga a aparência e as preferências e cancela as reservas pendentes. O hotel mantém o nome, o e-mail e o histórico.
_Evitar_: Anonimização, Exclusão de usuário.

**Conta excluída**:
Conta que passou pela exclusão de conta. Não autentica nem renova a sessão. O mesmo e-mail pode fazer um novo cadastro, que cria outro usuário.

**Ativo**:
Usuário cuja conta não é uma conta excluída. Só a sessão de um usuário ativo escreve dados.

**Senha descartada**:
Senha que ninguém conhece, o Argon2 de um segredo aleatório, que substitui a senha na exclusão de conta.

**Despedida**:
Mensagem enviada ao e-mail da conta depois da exclusão de conta, com as reservas pendentes canceladas. Não autoriza nada.

## Aparência

**Aparência**:
Avatar, capa e frase que o usuário escolhe para a própria conta. O que ele não escolheu fica com o padrão do site.
_Evitar_: Perfil.

**Avatar**:
Imagem que identifica o usuário na conta: uma imagem pronta ou uma imagem enviada.
_Evitar_: Foto de perfil.

**Capa**:
Imagem larga exibida atrás do avatar: uma imagem pronta ou uma imagem enviada.

**Imagem pronta**:
Imagem oferecida pelo hotel para o avatar ou para a capa, identificada por um código. O desenho e o nome ficam no site.

**Imagem enviada**:
Imagem que o próprio usuário envia para o avatar ou para a capa. Uma nova substitui a anterior do mesmo tipo.
_Evitar_: Imagem própria.

**Frase**:
Texto curto, de até 80 caracteres, que o usuário escreve sobre si.

## Reservas e estadia

**Cliente**:
Pessoa cadastrada que solicita reservas. Todo usuário é cliente.

**Tipo de acomodação**:
Categoria que reúne descrição, capacidade, diária de catálogo, uma foto e amenidades de acomodações com as mesmas características.

**Código do tipo de acomodação**:
Identificador estável de um tipo de acomodação, em letras minúsculas, números e hífen, como `suite-falesia`. Não muda depois de criado; o nome pode mudar.

**Catálogo**:
Vitrine pública dos tipos de acomodação oferecidos pelo hotel, com descrição, capacidade, diária de catálogo, uma foto e amenidades. Não exige sessão nem contém dados pessoais.

**Acomodação**:
Unidade física do hotel, identificada por um número e pertencente a um tipo de acomodação.
_Evitar_: Tipo de acomodação como sinônimo de unidade física.

**Reserva**:
Solicitação de um cliente para ocupar uma acomodação durante um período de estadia.

**Disponibilidade**:
Datas em que o check-in num tipo de acomodação é possível, cada uma com a data máxima de check-out. A noite do check-out não conta: o check-out pode ser no dia do check-in de outra reserva. É calculada no momento da consulta e não reserva a acomodação.
_Evitar_: Disponibilidade no sentido de tempo em que o sistema fica no ar.

**Quantidade de hóspedes**:
Número de pessoas que ocupam a acomodação durante a estadia, limitado à capacidade do **Tipo de acomodação**.

**Valor total**:
Valor da estadia de uma **Reserva**: o número de noites vezes a **Diária contratada**. A noite do check-out não conta.

**Diária contratada**:
Preço por noite acordado na reserva, preservado mesmo quando a diária de catálogo muda. É uma explicitação proposta para manter o valor histórico da contratação.

**Horário de check-in**:
Hora a partir da qual o cliente ocupa a acomodação: 15h da data de check-in, no fuso `Europe/Athens`.

**Horário de check-out**:
Hora limite para o cliente deixar a acomodação: 12h da data de check-out, no fuso `Europe/Athens`.

**Reserva paga por vir**:
Reserva confirmada com data de check-in de hoje em diante, no fuso `Europe/Athens`. Bloqueia a exclusão de conta. A reserva com check-in passado e check-out futuro não é paga por vir.

**Prazo de cancelamento**:
Limite até o qual o cliente cancela uma reserva confirmada: 72 horas antes do **Horário de check-in**. Depois dele, ninguém cancela a reserva.

**Prazo de expiração**:
Limite até o qual uma reserva pendente pode ser paga antes de o sistema a cancelar: 72 horas após a criação ou no **Horário de check-in**, o que vier primeiro, com mínimo de 30 minutos.

**Amenidade**:
Comodidade oferecida por um tipo de acomodação, como ar-condicionado ou acesso à internet.

**Evento de auditoria**:
Registro de uma ação realizada por um ator.

**Ator**:
Quem realizou a ação registrada em um evento de auditoria: um usuário ou o sistema. Uma ação só é do sistema quando nenhuma pessoa a realizou diretamente, como a expiração de uma reserva pendente.

## Cobrança e pagamento

**Cobrança**:
Valor devido ao hotel por uma reserva. Cada reserva tem no máximo uma cobrança, que continua a mesma a cada nova tentativa de pagamento.
_Evitar_: Pagamento como sinônimo de cobrança.

**Pagamento**:
Tentativa de quitar uma cobrança, atualmente realizada exclusivamente por PIX. Pode expirar ou ser cancelada sem que nenhum dinheiro tenha sido transferido.

**Pagamento PIX**:
Pagamento simulado de uma cobrança por um link com token, válido por 30 minutos.
_Evitar_: Cobrança PIX.

**Reembolso**:
Devolução ao cliente do **Valor total** de uma reserva confirmada e cancelada até o **Prazo de cancelamento**. No pagamento simulado, o reembolso marca a cobrança como `REEMBOLSADA`. Nenhum valor é transferido.

## Preferências

**Preferências**:
Escolhas de exibição e de acessibilidade do site que acompanham o usuário em qualquer aparelho: tema, cursor, efeito de toque, foco, fonte, tamanho do texto, alto contraste, rodapé e formato das fotos. Uma preferência que o usuário nunca escolheu fica com o valor do aparelho. As escolhas de desempenho, como a rolagem suave, dependem do aparelho e não são preferências.
_Evitar_: Configurações, que são do servidor.

**Tema**:
Paleta clara ou escura do site. Sem tema escolhido, o site segue o do aparelho.
