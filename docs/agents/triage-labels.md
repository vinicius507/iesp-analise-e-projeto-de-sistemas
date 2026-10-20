# Labels de triagem

Mapeamento dos papéis internos das skills para as labels do GitHub:

| Papel interno | Label no GitHub | Significado |
|---|---|---|
| `needs-triage` | `triagem` | Precisa de avaliação do mantenedor |
| `needs-info` | `aguardando-informacoes` | Aguarda informações ou esclarecimentos |
| `ready-for-agent` | `pronto` | Especificado e pronto para execução por agente |
| `ready-for-human` | `pronto` | Pronto para implementação humana |
| `wontfix` | `descartado` | Não será realizado |

Ao aplicar uma label, use a coluna “Label no GitHub”, não o
identificador interno.

Os dois papéis de prontidão usam intencionalmente a mesma label.
Não crie labels separadas para agentes e humanos. Quando essa
distinção importar, registre-a na descrição ou em um comentário.
A label `pronto`, sozinha, não indica execução autônoma por agente.
