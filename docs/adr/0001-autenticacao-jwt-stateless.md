# Autenticação com JWTs sem estado de sessões

> **Nota:** a parte sobre um refresh copiado renovar a sessão indefinidamente foi restringida pelo [ADR 0018](0018-redefinicao-de-senha-recusa-refresh-anterior.md): a redefinição de senha faz o refresh anterior ser recusado. A decisão de não manter estado de sessões continua válida.

Para o escopo acadêmico, adotamos access e refresh tokens JWT sem tabela de sessões, lista de revogação ou rotação de uso único. Preferimos a simplicidade operacional à revogação imediata oferecida por sessões persistidas. Decisão aceita na [especificação de autenticação (#1)](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1), ainda pendente de implementação.

## Consequências

- Access válido por 5 minutos; refresh por 7 dias. Cada renovação emite novos access e refresh tokens, substituindo ambos os cookies e reiniciando os respectivos prazos a partir da renovação. O prazo do refresh é deslizante, sem limite absoluto contado do login. Esta revisão da #1 substitui a decisão anterior de refresh com prazo absoluto e renovação somente do access.
- Emitir novos tokens não invalida os anteriores: cada um permanece válido até seu próprio vencimento. Logout limpa cookies, mas não revoga cópias dos tokens.
- Um refresh copiado pode gerar novos access e refresh tokens, inclusive depois do logout. Com prazo deslizante, essa cadeia pode continuar indefinidamente se cada refresh for usado antes de expirar. Aceitamos e documentamos essa limitação para a demonstração acadêmica, em vez de introduzir controle de sessões.
- Não há detecção de reutilização, encerramento remoto ou garantia de consumo único do refresh. Múltiplos logins são independentes.
- Cookies não corrigem essas limitações. Se revogação ou detecção de reutilização se tornarem necessárias, esta decisão deve ser revista com estado no servidor.
- A migração inicial contém somente usuários; perfis ficam adiados, não eliminados do modelo futuro.
