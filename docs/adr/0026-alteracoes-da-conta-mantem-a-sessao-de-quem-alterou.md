# Alterações da conta mantêm a sessão de quem alterou

O usuário autenticado pode alterar o próprio nome (`PATCH /api/auth/me`) e trocar a senha (`POST /api/auth/change-password`). A sessão guarda o nome no access token ([ADR 0011](0011-sessao-no-access-token.md)), e a troca de senha recusa o refresh emitido antes dela ([ADR 0018](0018-redefinicao-de-senha-recusa-refresh-anterior.md)). Sem cuidado, o nome novo só apareceria na próxima renovação, e quem trocou a senha perderia a própria sessão. Por isso, as duas rotas emitem uma nova sessão nos cookies, e a troca de senha usa um único instante para `senha_alterada_em` e para o `iat` dos tokens novos.

## Consequências

- O navegador que alterou continua autenticado e já recebe o nome novo na sessão. Os outros dispositivos veem o nome novo na próxima renovação.
- Depois da troca de senha, o refresh dos outros dispositivos é recusado, como na redefinição. O access token deles continua valendo até expirar, em até 5 minutos.
- A troca de senha invalida os links de recuperação abertos, como a redefinição.
- A troca exige a senha atual. A senha atual errada responde 403 `Senha atual incorreta.`, não 401: para o cliente, o 401 quer dizer que a sessão acabou, e ele tiraria o usuário da tela. A senha atual aceita qualquer texto de 1 a 128 caracteres, sem a regra de composição, porque uma conta anterior à política ainda precisa comprovar a senha que tem.
- O instante único vem do relógio da aplicação, e não do `now()` do banco. A redefinição continua usando o `now()` do banco.
- Não há limite de tentativas da senha atual. Quem tem uma sessão roubada pode tentar adivinhar a senha atual; aceitamos esse risco, que é o mesmo do login.
- Não há evento de auditoria das alterações da conta.

## Alternativas descartadas

Exigir um novo login depois da troca de senha evitaria o instante compartilhado, mas tiraria do usuário a tela em que ele acabou de trocar a senha. Responder 401 para a senha atual errada seguiria a regra de que nenhuma rota responde 403 ([ADR 0025](0025-sem-perfil-na-sessao.md)), mas misturaria "sessão acabou" com "senha errada" no cliente. Consultar o banco a cada leitura da sessão mostraria o nome novo em todos os dispositivos na hora, ao custo de desfazer o ADR 0011.
