# Alterações da conta mantêm a sessão de quem alterou

O usuário autenticado pode alterar o próprio nome (`PATCH /api/auth/me`) e trocar a senha (`POST /api/auth/change-password`). A sessão guarda o nome no access token ([ADR 0011](0011-sessao-no-access-token.md)), e a troca de senha recusa o refresh emitido antes dela ([ADR 0018](0018-redefinicao-de-senha-recusa-refresh-anterior.md)). Se as rotas não emitirem uma nova sessão, o nome novo só aparece na próxima renovação. Além disso, quem trocou a senha perde a própria sessão. Por isso, as duas rotas emitem uma nova sessão nos cookies. A troca de senha usa um único instante para `senha_alterada_em` e para o `iat` dos tokens novos.

## Consequências

- O navegador que alterou continua autenticado e já recebe o nome novo na sessão. Os outros dispositivos veem o nome novo na próxima renovação.
- Depois da troca de senha, o refresh dos outros dispositivos é recusado, como na redefinição. O access token deles continua valendo até expirar, em até 5 minutos.
- A troca de senha invalida os links de recuperação abertos, como a redefinição.
- A troca exige a senha atual. Com a senha atual errada, a API responde `403` "Senha atual incorreta.", não `401`. O frontend lê o `401` como sessão encerrada e tira o usuário da tela.
- A senha atual aceita de 1 a 128 caracteres, sem a regra de composição. Assim, uma conta anterior à política comprova a senha que tem.
- A senha atual é verificada antes de gerar o hash da senha nova, e fora da transação de escrita. Uma tentativa errada custa um só Argon2, e nenhuma conexão espera o Argon2.
- O instante único vem do relógio da aplicação, e não do `now()` do banco. A redefinição também usa esse relógio. Nas duas, `senha_alterada_em` e `atualizado_em` recebem o mesmo instante.
- Não há limite de tentativas da senha atual. Quem tem uma sessão roubada pode tentar adivinhar a senha atual; aceitamos esse risco, que é o mesmo da autenticação.
- Duas trocas de senha ao mesmo tempo não bloqueiam a linha do usuário. As duas respondem `204`, e vale a última gravação. O refresh de uma das sessões pode ser recusado depois. Aceitamos esse risco: bloquear a linha prenderia a conexão durante o Argon2.
- Não há evento de auditoria das alterações da conta.

## Alternativas descartadas

Exigir uma nova autenticação depois da troca evitaria o instante compartilhado. Mas o usuário perderia a tela em que acabou de trocar a senha. Responder `401` para a senha atual errada seguiria a regra de que nenhuma rota responde `403` ([ADR 0025](0025-sem-perfil-na-sessao.md)). Mas misturaria "sessão acabou" com "senha errada" no frontend. Consultar o banco a cada leitura da sessão mostraria o nome novo em todos os dispositivos na hora, ao custo de desfazer o ADR 0011.
