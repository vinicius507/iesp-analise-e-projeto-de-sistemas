# Imagens da aparência em corpo binário

A [aparência](../../GLOSSARY.md#aparência) aceita uma imagem enviada para a foto de perfil e outra para a capa. Decidimos que essas imagens trafegam como corpo binário, não em JSON: o envio é um `PUT` com `Content-Type` `image/jpeg`, `image/png` ou `image/webp` e os bytes da imagem no corpo, e a leitura é um `GET` que devolve `image/webp`. O servidor nunca guarda os bytes recebidos: abre a imagem com o Pillow, reduz o lado maior a 320 px na foto de perfil e a 960 px na capa e a codifica de novo em WebP, sem metadados. O resultado fica numa coluna `bytea` do PostgreSQL, uma linha por usuário e tipo de imagem, e uma imagem nova substitui a anterior. Preferimos uma dependência nova e uma exceção às regras de JSON a guardar um arquivo que não sabemos o que contém.

## Consequências

- O Pillow entra nas dependências. Reabrir a imagem garante que o arquivo é uma imagem de verdade, e a nova codificação descarta EXIF, GPS e qualquer conteúdo escondido nos bytes originais (RNF-003, RNF-009).
- O corpo é lido aos poucos e recusado com 413 assim que passa do limite: 100 KB para a foto de perfil e 300 KB para a capa. Um `Content-Type` fora dos três aceitos responde 415, e uma imagem que o Pillow não abre, ou com mais pixels que o limite, responde 422. O limite de pixels vem antes da decodificação, contra imagens pequenas em bytes e enormes em memória.
- O pior caso por usuário é de 400 KB, e cada envio substitui o anterior, sem histórico. Por isso as imagens cabem no banco, sem um serviço de armazenamento de objetos.
- O `GET` da imagem é da própria sessão: um usuário só lê as imagens que ele enviou. A resposta leva `Cache-Control: private, no-cache` e `X-Content-Type-Options: nosniff`. O `GET /api/aparencia` informa quando cada imagem foi enviada, e o cliente usa esse instante para renovar a cópia em cache.
- As rotas de imagem não usam `require_json`. Em `tests/http/test_openapi.py`, um corpo `image/*` é documentado como `string` `binary`, sem `$ref` nem exemplo, e uma resposta `image/webp` dispensa o exemplo JSON. As demais rotas da aparência seguem as regras de JSON.
- O código das imagens prontas fica no banco só para a FK. O nome e o desenho de cada uma ficam no site.

## Alternativas descartadas

- **Base64 dentro do JSON:** manteria as regras de JSON, mas aumentaria o corpo em um terço e obrigaria a decodificar antes de medir.
- **`multipart/form-data`:** o `python-multipart` já vem com `fastapi[standard]`, mas um formulário com um único arquivo só acrescentaria o nome do campo e a análise do formulário.
- **Armazenamento de objetos (S3 ou compatível):** separaria os arquivos do banco, mas exigiria um serviço novo, credenciais e uma limpeza que acompanhasse a exclusão do usuário. Com 400 KB por usuário no pior caso, o custo não se paga hoje.
- **Guardar os bytes recebidos:** dispensaria o Pillow, mas guardaria metadados de localização e aceitaria qualquer arquivo que dissesse ser imagem.
