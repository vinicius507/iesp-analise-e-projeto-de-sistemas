# Redefinição de senha recusa o refresh anterior

Trocar a senha precisa tirar o acesso de quem copiou uma sessão: pelo [ADR 0001](0001-autenticacao-jwt-stateless.md), um refresh copiado renovaria a sessão indefinidamente, mesmo depois de a vítima redefinir a senha. Por isso, a renovação compara o `iat` do refresh com `usuarios.senha_alterada_em` e recusa o token emitido antes da troca. Continuamos sem tabela de sessões nem lista de revogação: a renovação já consultava o usuário, e essa consulta passa a ler também a data da troca.

## Consequências

- A regra fica em `IdentidadeService.renovar`. O `TokensService` só devolve `usuario_id` e `emitido_em`, sem conhecer regras de domínio ([ADR 0008](0008-mecanismos-de-autenticacao-na-identidade.md)).
- O access token já emitido continua valendo até expirar, em até 5 minutos. A consulta da sessão segue sem acessar o banco ([ADR 0011](0011-sessao-no-access-token.md)), e aceitamos esse limite de forma explícita.
- Todos os dispositivos do usuário precisam se autenticar de novo depois da redefinição, não só o da cópia. Sem estado de sessões, não há como distingui-los.
- O `iat` tem precisão de segundos, então a comparação usa `senha_alterada_em` truncada em segundos: um refresh emitido no mesmo segundo da troca é aceito. Sem o truncamento, quem se autentica logo depois de redefinir poderia ter a renovação recusada. O custo é que um refresh copiado e emitido nesse mesmo segundo sobrevive à troca.
- O `iat` vem do relógio da aplicação e `senha_alterada_em`, do relógio do banco. Assumimos relógios próximos; uma diferença grande recusaria sessões novas ou aceitaria refresh antigos.
- A redefinição e a troca de senha com sessão ativa alteram `senha_alterada_em`, e as duas invalidam os links de recuperação abertos. A troca mantém a sessão de quem trocou: ela emite tokens novos com o mesmo instante gravado em `senha_alterada_em` ([ADR 0026](0026-alteracoes-da-conta-mantem-a-sessao-de-quem-alterou.md)).
- O logout continua sem revogar tokens: o restante do ADR 0001 permanece em vigor.

## Alternativas descartadas

Uma tabela de sessões daria revogação imediata e por dispositivo, mas reverteria o ADR 0001 para resolver um único caso. Consultar o banco também na leitura da sessão eliminaria os 5 minutos, ao custo de desfazer o ADR 0011 em toda rota protegida. Um contador de versão da senha nos tokens dispensaria a comparação de relógios, mas acrescentaria um claim e uma coluna sem outro uso. Guardar a senha em uma tabela própria teria um único campo de negócio e deixaria a relação 1:1 só no código; vale reavaliá-la se surgirem outros métodos de autenticação, histórico de senhas ou MFA.
