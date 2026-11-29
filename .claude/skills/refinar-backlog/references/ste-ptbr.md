# STE adaptado ao PT-BR

Regras de escrita das issues, adaptadas do Simplified Technical English. O
objetivo é que qualquer pessoa do grupo leia a issue uma vez e saiba o que
fazer, sem interpretar.

## Frases

- Uma ideia por frase. Frases de instrução com até 20 palavras; descrições com
  até 25.
- Voz ativa e sujeito explícito quando houver ambiguidade: "A API recusa…",
  não "É recusado…".
- Instruções começam com verbo no infinitivo: "Enviar", "Mostrar", "Remover".
- Uma ação por item de Todo. Se um item tem "e depois", divida.

## Palavras

- Use os termos do `GLOSSARY.md` e evite os sinônimos que ele rejeita. Para
  telas e textos do frontend, use o rótulo exato que aparece na tela
  ("Criar conta", "Entrar").
- Um termo por conceito em toda a issue. Não alterne "acomodação" e "quarto".
- Nomes de código, rotas, arquivos, comandos e status HTTP entre crases.
- Sem modais vagos: nada de "deve-se", "seria interessante", "idealmente",
  "se possível", "talvez". Se algo é opcional, diga quando fazer.
- Sem gírias e sem abreviações que não estejam no glossário.

## Critérios de aceite

- Formato: "Com <condição>, <sujeito> <resultado observável>."
- O resultado é algo que se vê na tela, na resposta da API, no banco ou na
  saída de um comando. "O código fica limpo" não é critério.
- Números exatos em vez de qualificadores: "até 72 horas", não "em pouco tempo".

## Antes e depois

| Evite | Prefira |
|---|---|
| Seria interessante tratar os erros da API de forma amigável. | Com `409`, mostrar "E-mail já cadastrado." no campo E-mail. |
| Deve-se fazer a integração do login considerando o refresh. | Enviar `email` e `senha` para `POST /api/auth/login`. |
| A reserva expira depois de um tempo. | Com a reserva pendente por 72 horas, o sistema a cancela. |
