# Objetos de domínio como saída HTTP

Respostas HTTP usam o objeto de domínio diretamente quando o contrato público coincide com ele. Um schema de resposta só existe quando o contrato diverge do domínio: campos omitidos ou renomeados, ou dados compostos de vários objetos. Entradas continuam em schemas próprios. A identidade tinha `IdentificacaoUsuario` no domínio e `UsuarioPublico` no schema, com os mesmos campos e uma cópia campo a campo na rota de cadastro: uma duplicação não intencional, que tende a se repetir em cada novo módulo. As duas deram lugar a um único `Usuario`.

## Consequências e trade-offs

- `/register` devolve o `Usuario` retornado pelo serviço, e `/me` devolve a `Sessao` ([ADR 0011](0011-sessao-no-access-token.md)), sem conversão.
- Uma mudança no objeto de domínio altera a API sem passar por um schema. Quem altera o domínio precisa verificar o contrato público, e campos sensíveis nunca entram em objetos de domínio expostos: o hash de senha fica em `UsuarioComCredenciais`, que nenhuma rota devolve.
- Regras de validação de valores definidos pelo usuário, como `NomeUsuario` e `SenhaCadastro`, ficam apenas nos schemas de entrada das operações que definem esses valores, como o cadastro. Objetos de domínio não revalidam dados lidos do banco, para que uma política de entrada mais rígida não torne inválidos usuários já existentes. Os limites numéricos continuam no domínio, compartilhados por schemas e persistência.
- A duplicação intencional continua permitida quando os conceitos são distintos. O critério é o contrato coincidir, não os campos parecerem iguais.
