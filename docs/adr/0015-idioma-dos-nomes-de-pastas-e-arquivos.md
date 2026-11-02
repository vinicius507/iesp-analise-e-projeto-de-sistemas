# Idioma dos nomes de pastas e arquivos

Substitui em parte o [ADR 0007](0007-idioma-do-codigo.md), na lista de arquivos de módulo. O 0007 regula identificadores, mas não diz em que idioma nomear pastas e arquivos, e o repositório misturava os dois sem critério: `modules/identity/` ao lado de `senhas.py`, `schema.py` em um módulo e `schemas.py` em outro. Quem adiciona um módulo precisava adivinhar. Decidimos que o idioma do nome de uma pasta ou arquivo segue o que ele nomeia:

- **Termo do [glossário](../../GLOSSARY.md):** fica em português, exatamente como o termo, sem tradução. Ex.: `identidade/`, `senhas.py`. O termo entra no glossário antes de virar pasta ou arquivo.
- **Papel estrutural:** fica em inglês. Ex.: `router`, `service`, `repository`, `domain`, `schemas`, `errors`, `dependencies`.
- **Mecanismo técnico fora do glossário:** fica em inglês. Ex.: `tokens.py`, `cookies.py`.
- **Módulo técnico:** fica em inglês. Ex.: `health`.

## Consequências

- **Mudança em relação à prática anterior:** `modules/identity/` passou a `modules/identidade/`, e `identity/schema.py` passou a `identidade/schemas.py`. Os testes acompanham os novos nomes.
- Os nomes de papel estrutural são fixos: quando o arquivo existe, o nome é aquele, com `schemas.py` no plural.
- Os nomes de pastas e arquivos ficam bilíngues, como os identificadores do 0007, e de forma igualmente previsível: um nome em português sinaliza um conceito do domínio, verificável no glossário.
- Renomear uma pasta de módulo é caro, porque atravessa imports, testes e links de documentação. Por isso a regra foi aplicada antes de novos módulos existirem.
