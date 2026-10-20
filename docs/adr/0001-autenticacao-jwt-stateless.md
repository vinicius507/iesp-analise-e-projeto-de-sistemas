# Autenticação com JWTs sem estado de sessões

Para o escopo acadêmico, adotamos access e refresh tokens JWT sem tabela de sessões, lista de revogação ou rotação de uso único. Preferimos a simplicidade operacional à revogação imediata oferecida por sessões persistidas. Decisão aceita na [especificação de autenticação (#1)](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1), ainda pendente de implementação.

## Consequências

- Access válido por 5 minutos; refresh por 7 dias absolutos desde o login. Renovar emite somente novo access, sem substituir o refresh ou estender seu prazo.
- Logout limpa cookies, mas não revoga cópias dos tokens. Um access copiado funciona até expirar; um refresh copiado pode gerar novos access até seu vencimento, inclusive depois do logout.
- Não há detecção de reutilização, encerramento remoto ou garantia de consumo único do refresh. Múltiplos logins são independentes.
- Cookies e CSRF não corrigem essas limitações. Se revogação ou detecção de reutilização se tornarem necessárias, esta decisão deve ser revista com estado no servidor.
- A migração inicial contém somente usuários; perfis e idioma ficam adiados, não eliminados do modelo futuro.
