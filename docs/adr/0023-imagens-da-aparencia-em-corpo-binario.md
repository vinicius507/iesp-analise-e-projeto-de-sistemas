# Imagens da aparência em corpo binário

A [aparência](../../GLOSSARY.md#aparência) aceita uma imagem enviada para o avatar e outra para a capa. Decidimos que essas imagens trafegam como corpo binário, não em JSON. O envio é um `PUT /api/aparencia/avatar` ou `PUT /api/aparencia/capa`. O `Content-Type` é `image/jpeg`, `image/png` ou `image/webp`, e o corpo leva os bytes da imagem. A leitura é um `GET` na mesma rota e devolve `image/webp`. O servidor nunca guarda os bytes recebidos. Ele abre a imagem com o Pillow e regrava a imagem em WebP, sem metadados. O lado maior fica com até 320 px no avatar e até 960 px na capa. O resultado fica numa coluna `bytea` do PostgreSQL, com uma linha por usuário e tipo de imagem. Uma imagem nova substitui a anterior. Preferimos uma dependência nova e uma exceção às regras de JSON a guardar um arquivo de conteúdo desconhecido.

## Consequências

- O Pillow entra nas dependências. Abrir a imagem prova que o arquivo é uma imagem de verdade. Regravar a imagem descarta EXIF, GPS e qualquer conteúdo escondido nos bytes originais (RNF-003, RNF-009).
- O roteador lê o corpo aos poucos. Ele recusa o corpo com 413 assim que passa do limite: 100 KB no avatar e 300 KB na capa. Um `Content-Length` acima do limite é recusado antes da leitura. Um `Content-Type` fora dos três aceitos responde 415.
- Esses dois erros são de transporte: `ImageTooLargeError` e `UnsupportedImageTypeError` são exceções comuns no `router.py`, como o `JSONRequiredError` da camada HTTP. Os erros da imagem em si são de domínio e ficam em `errors.py`.
- Regravar a imagem segue esta ordem:
  1. ler só o cabeçalho e recusar com 422 uma imagem com mais de 4096 × 4096 pixels;
  2. pedir ao Pillow, com `draft`, que decodifique um JPEG já reduzido;
  3. aplicar a orientação do EXIF;
  4. converter para RGB, ou para RGBA quando a imagem tem transparência;
  5. reduzir o lado maior com `thumbnail`;
  6. gravar em WebP com qualidade 85.
- O limite de pixels vem antes da decodificação. Ele barra imagens pequenas em bytes e enormes em memória. Uma imagem que o Pillow não abre também responde 422.
- A imagem regravada passa pelo mesmo limite de bytes. Uma imagem que passou na leitura pode ficar maior em WebP. Nesse caso, o envio responde 413.
- O pior caso por usuário é de 400 KB. Cada envio substitui o anterior, sem histórico. Por isso as imagens cabem no banco, sem um serviço de armazenamento de objetos.
- O `GET` da imagem é da própria sessão: um usuário só lê as imagens que ele enviou. A resposta leva `Cache-Control: private, no-cache` e `X-Content-Type-Options: nosniff`.
- O `GET /api/aparencia` devolve cada imagem como uma imagem pronta (`codigo`) ou uma imagem enviada (`enviada_em`). O cliente usa `enviada_em` para renovar a cópia em cache.
- As rotas de imagem não usam `require_json`. Em `tests/http/test_openapi.py`, um corpo `image/*` é documentado como `string` `binary`, sem `$ref` nem exemplo. Uma resposta `image/webp` dispensa o exemplo JSON. As demais rotas da aparência seguem as regras de JSON.
- O código das imagens prontas fica no banco só para a FK. O nome e o desenho de cada uma ficam no site.

## Alternativas descartadas

- **Base64 dentro do JSON:** manteria as regras de JSON. Mas aumentaria o corpo em um terço e obrigaria a decodificar antes de medir.
- **`multipart/form-data`:** o `python-multipart` já vem com `fastapi[standard]`. Mas um formulário com um único arquivo só acrescentaria o nome do campo e a análise do formulário.
- **Armazenamento de objetos (S3 ou compatível):** separaria os arquivos do banco. Mas exigiria um serviço novo, credenciais e uma limpeza junto com a exclusão do usuário. Com 400 KB por usuário no pior caso, o custo não se paga hoje.
- **Guardar os bytes recebidos:** dispensaria o Pillow. Mas guardaria metadados de localização e aceitaria qualquer arquivo que dissesse ser imagem.
