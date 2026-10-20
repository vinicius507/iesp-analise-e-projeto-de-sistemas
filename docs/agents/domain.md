# Documentação de domínio

## Layout

Este repositório usa contexto único:

- `GLOSSARY.md` na raiz: vocabulário do domínio.
- `docs/adr/`: registros de decisões arquiteturais.

## Antes de explorar o código

Leia `GLOSSARY.md` e os ADRs relacionados à área em que vai trabalhar.

Se algum desses arquivos ou diretórios não existir, prossiga
silenciosamente. Não sinalize sua ausência nem proponha criá-los
antecipadamente. A skill `domain-modeling` os cria conforme termos
e decisões forem definidos.

## Vocabulário

Use os termos definidos no glossário ao nomear conceitos em issues,
propostas, hipóteses e testes. Evite os sinônimos que ele rejeita.

Se um conceito necessário não estiver no glossário, avalie se está
introduzindo linguagem desnecessária ou se há uma lacuna real.
Nesse último caso, registre a lacuna para `domain-modeling`.

## Conflitos com decisões

Se uma proposta contrariar um ADR existente, explicite o conflito
e a justificativa para reconsiderar a decisão. Não a substitua
silenciosamente.

## Idioma

Escreva a documentação de domínio em português brasileiro.
Preserve identificadores técnicos quando necessário.
