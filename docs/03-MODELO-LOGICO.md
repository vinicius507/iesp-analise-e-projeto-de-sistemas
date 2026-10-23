# Modelo lógico — Aegir Hotel

## 1. Escopo e artefatos

- **ERD Mermaid:** [`diagramas/03-modelo-logico.mmd`](diagramas/03-modelo-logico.mmd).
- **Domínio:** [`../GLOSSARY.md`](../GLOSSARY.md).
- **Bases:** [requisitos](01-REQUISITOS.md), [casos de uso](02-CASOS-DE-USO.md) e [classes](diagramas/02-diagrama-de-classes.mmd).

Modelo acadêmico com **20 tabelas**, em terceira forma normal (3FN) sob as premissas abaixo. Toda a persistência estruturada e vetorial fica no **PostgreSQL com pgvector**. E-mails são enviados pelo **Resend ou serviço similar**, integrado pela aplicação. Não são necessários banco vetorial separado, Redis ou fila própria de e-mails para esta proposta.

Este documento não é uma migração SQL. No ERD, `PK`, `FK` e `UK` indicam chave primária, estrangeira e unicidade individual. Vários atributos marcados como PK formam uma chave composta. Unicidades compostas adicionais são descritas adiante. Nomes de tabelas usam snake_case no plural; colunas e FKs preservam nomes no singular. Campos são obrigatórios salvo indicação de opcionalidade pelo sufixo `?` no tipo, como `uuid?` e `timestamptz?`. `numeric` monetário significa `numeric(12,2)`, em reais; `vector` será `vector(D)` após escolher o modelo de embeddings. Datas de estadia usam `date`; instantes usam `timestamptz`.

### Entrega incremental de autenticação

A [issue #1](https://github.com/vinicius507/iesp-analise-e-projeto-de-sistemas/issues/1) define a primeira migração: usuário com UUID, nome completo obrigatório, e-mail único sem distinção de caixa, hash de senha, `criado_em` e `atualizado_em`. A aplicação remove espaços nas extremidades do nome e valida 3–125 caracteres; o banco exige somente `NOT NULL` e o máximo de 125 caracteres via `varchar`, sem `CHECK` de mínimo. Perfil, idioma e desativação ficam fora dessa entrega; as regras abaixo continuam sendo o modelo futuro, não o schema inicial. Não há autorização diferenciada de Cliente e Recepcionista nesta etapa.

Usar `criado_em` e `atualizado_em` nas tabelas que necessitem acompanhar criação e atualização, com instantes em UTC e fuso horário. Inicializar ambos na inserção e alterar apenas `atualizado_em` nas atualizações. No ERD, o par aparece em usuários, catálogo, reservas, pagamentos, cobranças e nas cinco tabelas de atendimento/conhecimento (conversas, mensagens, documentos, fragmentos e citações). A presença do par não autoriza editar conteúdo histórico: continuam válidas as regras de imutabilidade. Preservar timestamps de negócio, como `iniciada_em`, `enviada_em`, `coletado_em` e `ultima_atividade_em`, que não são substituídos pelos campos de auditoria. Idiomas, recuperações de senha e eventos de auditoria não recebem automaticamente esse par. Não duplicar esses campos em recursos especializados quando pertencerem à entidade generalizada; fatos históricos e registros especializados mantêm sua semântica própria de tempo. Esta convenção não antecipa migrações das demais tabelas.

A autenticação adota [JWTs sem estado de sessões](adr/0001-autenticacao-jwt-stateless.md) e [cookies na mesma origem](adr/0002-autenticacao-exclusiva-por-cookies.md). O recorte está implementado em `src/aegir_hotel/modules/identity/`, com a migration `0001_usuarios`; o restante do modelo permanece futuro.

## 2. Premissas e simplificações

1. Um hotel, uma moeda e uma acomodação física por reserva. Tipo de acomodação reúne características comuns; acomodação identifica a unidade reservável.
2. Cada conta tem exatamente um perfil: `cliente` ou `recepcionista`. O cadastro público sempre cria cliente; recepcionistas são provisionados administrativamente. Perfis não mudam nesta versão, preservando a coerência das relações históricas.
3. Português e Inglês são os idiomas exigidos. Textos de catálogo ficam em tipos_acomodacao_traducoes e amenidades_tipo_traducoes, com chave composta por entidade e idioma. Novos idiomas não exigem novas colunas, mas exigem atualizar os idiomas aceitos e a aplicação. Interface e templates de e-mail continuam localizados no código. idiomas centraliza os idiomas suportados como tabela de referência, sem tela de administração.
4. Amenidade pertence a um tipo de acomodação, sem catálogo global de amenidades. A mesma descrição pode aparecer em tipos distintos; não existe uma identidade global a sincronizar.
5. Diária uniforme durante a estadia. `diaria_contratada` preserva o preço acordado, e `valorTotal = (data_check_out - data_check_in) * diaria_contratada` é derivado. Sem tarifas sazonais, descontos ou reservas multiunidade neste escopo.
6. Apenas PIX: a interface Pagamento e sua implementação PagamentoPix são mapeadas em uma tabela. As cobranças permanecem separadas para permitir reemissão.
7. Chat exige cliente cadastrado e pode ter um recepcionista responsável. O prazo de expiração é derivado de `ultima_atividade_em + 30 minutos`.
8. Conhecimento é curado antes da inclusão. Cada documento é uma coleta identificada por ID, origem e instante; não há gestão formal de versões ou workflow editorial. Novas coletas não sobrescrevem evidências já citadas.

### O que saiu do desenho anterior

| Simplificação                                                            | Motivo e custo aceito                                                                                                    |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------ |
| CLIENTE e RECEPCIONISTA → perfil em usuarios                             | Não tinham atributos próprios. FKs agora garantem existência do usuário, não seu perfil; este exige validação adicional. |
| Traduções em tabelas próprias                                            | Nome e descrição dependem da entidade e do idioma; capacidade e preço não são duplicados.                                |
| Três tabelas de amenidades → amenidades_tipo e amenidades_tipo_traducoes | Características locais do tipo, com textos localizados, sem taxonomia global ou associação N:N.                          |
| Fonte separada → URL no documento                                        | A origem continua identificável, sem administrar uma entidade adicional.                                                 |
| Remoção de EMAIL_SAIDA                                                   | Envio pelo Resend, sem outbox própria; não há garantia de envio transacional durável.                                    |

Resultado em relação ao desenho original: **22 − 2 − 1 − 1 − 1 + 1 + 2 = 20 tabelas** (remoção das duas tabelas de perfis, da associação global de amenidades, da fonte e da outbox; inclusão de idiomas e de duas especializações de auditoria). A versão simplificada de 15 tabelas recebeu duas tabelas de tradução, uma tabela de referência de idiomas e duas especializações de auditoria. Permanecem recuperação de senha, fotos, cobranças, fragmentos, citações e auditoria porque representam necessidades concretas, não flexibilidade futura.

**Decisões ainda pendentes:** confirmação automática após PIX ou apenas manual; cancelamento pago e eventual devolução; prazo de bloqueio de reserva pendente; retenção LGPD; modelo/dimensão dos embeddings. O esquema não inventa reembolso nem expiração de reserva. Conforme a nota nas classes, reservas pendentes bloqueiam o período até cancelamento.

### Agrupamento por prioridade no ERD

A tabela de priorização dos requisitos define **RF-001 a RF-006 como Importantes**, **RF-007 a RF-014 como Desejáveis** e **RF-015 a RF-019 como Essenciais**. Conforme a legenda específica deste projeto, **Essencial é a menor prioridade: nice to have**, não obrigatório.

O modelo usa dois blocos `subgraph`: **Essencial — RF-015 a RF-019**, com seis tabelas, incluindo a especialização de auditoria da conversa, e **Core**, com as outras quatorze. Os rótulos das tabelas contêm apenas seus nomes, sem sufixos de prioridade. Os grupos são visuais, não schemas do PostgreSQL.

A representação usa a sintaxe nativa Mermaid `erDiagram`, com atributos, tipos, PKs, FKs, UKs e cardinalidades em pé de galinha. Os agrupamentos usam `subgraph`, suportado nas versões recentes do Mermaid. Por exemplo, `reservas ||--o| pagamentos : possui` significa que uma reserva tem zero ou um pagamento e cada pagamento pertence a exatamente uma reserva. A versão anterior foi validada com o parser do Mermaid **12.2.0**. A versão atual contém 20 entidades, 27 relacionamentos e dois grupos; a validação do parser precisa ser repetida após as alterações, incluindo os tipos com `?`. O visualizador utilizado também precisa suportar agrupamentos em ERD.

| Tabelas do grupo Essencial                       | Requisitos que justificam a classificação                                     |
| ------------------------------------------------ | ----------------------------------------------------------------------------- |
| conversas, mensagens                             | Atendimento pelo agente em RF-015 a RF-017 e escalonamento em RF-019          |
| documentos_conhecimento, fragmentos_conhecimento | Conhecimento para RF-015 a RF-017 e evidências de RF-018                      |
| citacoes                                         | Referências exigidas por RF-018                                               |
| eventos_auditoria_conversa                       | Especialização da auditoria do atendimento, incluindo escalonamento em RF-019 |

amenidades_tipo e amenidades_tipo_traducoes ficam nas estruturas compartilhadas: amenidades são características do tipo de acomodação no diagrama de classes, independentemente do chat. O agente consulta esses dados, mas não é o motivo de sua existência.

As outras quatorze tabelas **não recebem automaticamente a classificação Importante**: recuperacoes_senha atende RF-007 (Desejável), por exemplo. usuarios, tipos_acomodacao e sua tradução, entre outras tabelas compartilhadas, permanecem fora do grupo opcional. eventos_auditoria atende RNF-007 e operações de reserva, não exclusivamente o chat.

Os RNFs não receberam prioridade na tabela de requisitos; nenhuma foi inferida. Quando o módulo de chat for implementado, seus RNFs aplicáveis continuam válidos, incluindo expiração, privacidade e desempenho. O agrupamento não dispensa segurança, LGPD ou localização do restante do sistema.

O ERD continua representando o escopo completo. Em uma entrega sem o grupo Essencial, omitir também `eventos_auditoria_conversa` e restringir `eventos_auditoria.tipo_evento` às especializações disponíveis; não deixar FKs apontando para tabelas ausentes. A classificação é de implementação, não uma mudança nas cardinalidades do modelo completo.

## 3. Mapeamento das classes e do domínio

| Classes/elementos                    | Tabelas                                                                                                    | Interpretação                                                             |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| Usuario, Cliente, Recepcionista      | usuarios                                                                                                   | Herança mapeada em uma tabela com discriminador de perfil                 |
| TipoAcomodacao, fotos, amenidades    | tipos_acomodacao, tipos_acomodacao_traducoes, fotos_acomodacao, amenidades_tipo, amenidades_tipo_traducoes | Características comuns, coleções e textos por idioma em relações próprias |
| Acomodacao, Reserva                  | acomodacoes, reservas                                                                                      | Unidade física e contratação do período                                   |
| Pagamento, PagamentoPix, CobrancaPix | pagamentos, cobrancas_pix                                                                                  | Um pagamento por reserva, várias emissões PIX                             |
| Conversa, Mensagem                   | conversas, mensagens                                                                                       | Sessão, responsável e autoria                                             |
| referencias                          | documentos_conhecimento, fragmentos_conhecimento, citacoes                                                 | Origem e evidência de cada resposta                                       |
| Complementos dos requisitos          | recuperacoes_senha, eventos_auditoria, eventos_auditoria_reserva, eventos_auditoria_conversa, idiomas      | Uso único do token, auditoria com Table per Type e idiomas suportados     |

Enumerações das classes são atributos com CHECK ou ENUM, não novas tabelas. Fonte continua sendo um conceito do glossário, mas não precisa ser uma entidade independente. O modelo lógico é um mapeamento das classes, não uma reprodução de sua herança em tabelas.

## 4. Regras de integridade

### Identidade e catálogo

- E-mail único sem distinção de caixa, usando normalização e índice apropriado. Armazenar somente hash de senha com algoritmo apropriado.
- `reservas.cliente_id` e `conversas.cliente_id` referenciam `usuarios.id` com perfil `cliente`. `conversas.recepcionista_id` referencia usuarios com perfil `recepcionista`. Os comentários `usuarios.id WHERE perfil = '...'` no ERD descrevem a regra, não uma condição aplicada pela FK. Validar perfis na aplicação transacional ou em triggers: um CHECK comum não consulta outra tabela.
- Clientes só consultam suas reservas/conversas. Ações de recepção exigem perfil de recepcionista. FKs não substituem autorização; usar serviço de aplicação e/ou RLS.
- idiomas tem `codigo` como PK textual e `nome_nativo` obrigatório e não vazio. O código também é não vazio; o padrão é IETF BCP 47, com tamanho e normalização a definir antes da implementação. Português e Inglês continuam sendo os idiomas exigidos, mas seus códigos definitivos estão pendentes.
- As colunas `idioma` de usuarios, conversas, documentos_conhecimento, tipos_acomodacao_traducoes e amenidades_tipo_traducoes são FKs obrigatórias para `idiomas.codigo`. Não manter enum ou CHECK com uma lista paralela de idiomas. Restringir exclusão/alteração de códigos referenciados, sem cascata.
- A tabela é carregada por migration/seed controlado, sem CRUD público, campo de ativação ou tabela de traduções de idiomas. Inserir um idioma não traduz a interface nem habilita automaticamente seu suporte: catálogo, templates e aplicação precisam estar preparados.
- **Padrão adotado:** tags IETF BCP 47, que permitem indicar idioma e região (por exemplo, `pt-BR` e `en`). Os códigos definitivos para Português e Inglês, tamanho e normalização permanecem pendentes; os exemplos não fixam os valores do seed.
- As PKs `(tipo_acomodacao_id, idioma)` e `(amenidade_tipo_id, idioma)` impedem duas traduções da mesma entidade no mesmo idioma. Nome e descrição são obrigatórios e não vazios em ambas as tabelas de tradução, tanto de tipo de acomodação quanto de amenidade.
- Cada tipo e amenidade deve ter as duas traduções ao final da operação de cadastro. Criar entidade e traduções na mesma transação; validar a completude por serviço transacional ou constraint trigger diferida, inclusive ao excluir traduções. FK e cardinalidade `1..N` não garantem a presença dos dois idiomas.
- Consultar o catálogo juntando a tradução pelo idioma solicitado, sem duplicar características ou unidades. Capacidade positiva e valores monetários não negativos.
- `UNIQUE(tipo_acomodacao_id, ordem)` em fotos; ordem positiva. URLs apontam para arquivos estáticos ou armazenamento de objetos, não para outro banco de dados.
- `UNIQUE(tipo_acomodacao_id, codigo)` em amenidades_tipo. Código normalizado, não vazio e independente do idioma (por exemplo, `wifi`) identifica a amenidade dentro do tipo. Nomes traduzidos são rótulos, não identificadores únicos; não há unicidade global de nomes ou códigos.
- Token de recuperação aleatório, com prazo e uso único. Persistir somente hash; consumir atomicamente se ainda válido e não utilizado. O Resend entrega o link, mas não valida nem consome o token.

### Reserva e PIX

- `data_check_out > data_check_in`. Usar intervalo **[entrada, saída)**: saída no dia 12 permite outra entrada no dia 12.
- Impedir sobreposição para a mesma acomodação em reservas não canceladas. Consultar antes de inserir não resolve concorrência. No PostgreSQL, habilitar `btree_gist` e implementar restrição equivalente a:

```sql
EXCLUDE USING gist (
    acomodacao_id WITH =,
    daterange(data_check_in, data_check_out, '[)') WITH &&
) WHERE (status <> 'CANCELADA')
```

- Estados: `PENDENTE → CONFIRMADA → CHECK_IN_REALIZADO → CHECK_OUT_REALIZADO`; cancelamento proposto a partir de PENDENTE ou CONFIRMADA para `CANCELADA`. Cancelamento depois da entrada não está definido.
- Entrada real exige confirmação; saída real exige entrada e instante não anterior a ela. Estados e timestamps devem ser coerentes. Atualização de estado e auditoria ocorrem na mesma transação, com bloqueio de linha ou atualização condicional.
- `pagamentos.reserva_id` é único. O valor financeiro deve coincidir com o total contratado; não alterar datas/diária depois da criação do pagamento nesta versão.
- Pagamento: `AGUARDANDO` ou `CONFIRMADO`, com `confirmado_em` somente quando confirmado. Cobrança: `ATIVA`, `PAGA` ou `EXPIRADA`; expiração posterior à criação, e `paga_em`/`end_to_end_id` somente quando paga.
- Um pagamento tem ao menos uma cobrança; criar ambos na mesma operação e garantir essa condição ao final da transação. Uma FK sozinha não garante o mínimo de filhos.
- `txid` e `end_to_end_id` são únicos sob a premissa de um provedor/conta PIX; o segundo admite nulos antes da liquidação. Webhook deve ser autenticado e processado de forma idempotente, validando valor e pagamento associado.
- Reemissão não cria outro pagamento. Liquidações tardias ou duplicadas reais devem ser registradas e conciliadas, não apagadas para forçar uma cardinalidade artificial.

### Conversa, autoria e auditoria

- Conversa: `ATIVA`, `ESCALADA`, `ENCERRADA`, `EXPIRADA`. ESCALADA pode aguardar atendimento com responsável nulo.
- `ultima_atividade_em >= iniciada_em`. Atividade nesta versão é uma mensagem aceita de qualquer participante; leitura e manutenção não renovam o prazo.
- Antes de aceitar mensagem, validar sob bloqueio da conversa: se `agora >= ultima_atividade_em + 30 minutos`, rejeitar. Não é necessário job para garantir expiração. Ao materializar o estado EXPIRADA, registrar como encerramento o prazo calculado; estados terminais não aceitam novas mensagens.
- Autor humano é obrigatório para remetentes CLIENTE/RECEPCIONISTA e nulo para AGENTE_IA. Cliente deve ser o dono da conversa; recepcionista deve ser o responsável no instante do envio. Validar na aplicação transacional ou em triggers.
- Ordenar mensagens por `(enviada_em, id)`. Transferência de responsável não invalida mensagens anteriores.
- Auditoria append-only usa **Table per Type**: `eventos_auditoria` registra ator, `tipo_evento`, ação, instante e correlação; `eventos_auditoria_reserva` e `eventos_auditoria_conversa` guardam as FKs obrigatórias para o objeto auditado. Ator nulo representa o sistema. Ações incluem confirmação, cancelamento, entrada, saída e assunção de conversa.
- Cada especialização usa `evento_auditoria_id` como PK e FK para `eventos_auditoria.id`, sem identificador independente. O join é feito por essa chave compartilhada; `tipo_evento` identifica a especialização: `RESERVA` ou `CONVERSA`.
- Cada evento deve possuir exatamente uma especialização, coerente com o discriminador. PKs/FKs isoladas não garantem obrigatoriedade, exclusividade entre subtipos nem correspondência com `tipo_evento`; garantir essas regras por validação transacional e/ou constraint triggers diferidas. Persistir base e especialização na mesma transação da ação auditada.
- Uma operação que gere eventos para reserva e conversa cria eventos distintos com o mesmo `correlacao_id`. Eventos não são atualizados; não adicionar `atualizado_em` às tabelas de auditoria. Telemetria técnica fica nos logs da aplicação, não em novas entidades.

### RAG e citações

- documentos_conhecimento contém título, URL da origem, idioma, categoria e instante da coleta. `ativo` controla participação na busca, não substitui curadoria.
- Documentos são incluídos já revisados e com ao menos um fragmento; inclusão é transacional. Não há tabelas de ingestão ou estados de processamento.
- `UNIQUE(documento_id, ordem)` em fragmentos e `UNIQUE(mensagem_id, ordem)` em citações; ordens positivas. A PK composta da citação impede repetir o mesmo fragmento na mensagem.
- Somente mensagens da IA admitem citações. Respostas factuais exigem evidências; saudações e esclarecimentos podem não ter citações. A FK garante existência, não que o texto da resposta esteja fundamentado: isso exige avaliação da geração.
- Conteúdo e metadados históricos do documento/fragmentos são imutáveis. Atualização cria novo documento e desativa os anteriores substituídos em uma transação. A URL não é única: uma mesma origem pode ter várias coletas históricas. O responsável pela atualização informa quais documentos substitui.
- Citações antigas continuam apontando ao conteúdo original, mesmo desativado. Restringir exclusão de fragmentos/documentos citados. Uma URL externa pode mudar; a evidência preservada é o texto coletado, não uma garantia de imutabilidade do site.
- Habilitar `CREATE EXTENSION vector`; embedding é `vector(D)`, não JSON ou array. Usar um único modelo/revisão, dimensão e métrica configurados na aplicação, iguais na ingestão e consulta. Mesma dimensão não torna modelos diferentes compatíveis.
- Busca considera somente documentos ativos e filtros pertinentes de idioma/categoria. Índice HNSW deve usar operador compatível com a métrica escolhida, respeitando limites da versão instalada. Medir latência e qualidade da recuperação.
- Preços atuais e disponibilidade vêm das tabelas transacionais, não de embeddings potencialmente desatualizados. Não indexar dados pessoais, reservas ou histórico de chat no corpus público.
- Fallback do provedor de geração é configuração da aplicação; mudar o modelo de embeddings exige reprocessar o corpus, não apenas trocar o endpoint.

## 5. E-mails via Resend

A aplicação envia confirmação após a confirmação da reserva e envia o link após criar a recuperação de senha. Templates PT/EN ficam no código e credenciais em variáveis de ambiente. Não há tabelas de provedores, templates, entregas ou filas.

Falha de envio deve ser registrada sem segredos e permitir retentativa pela aplicação, sem desfazer a reserva nem afirmar que a entrega ocorreu. Recuperação pode gerar um novo token e invalidar o anterior em uma nova tentativa. Usar idempotência do provedor quando disponível.

**Limite aceito para o escopo acadêmico:** o Resend não torna envio e commit do PostgreSQL atômicos. Uma queda entre essas operações pode deixar um e-mail não enviado; não há recuperação durável automática garantida nem entrega exatamente uma vez. RF-007/RF-008 continuam exigindo integração funcional e teste de envio. Se for exigida garantia de recuperação após falhas, reintroduzir outbox ou mecanismo equivalente como infraestrutura.

## 6. Normalização

| Forma | Aplicação                                                                                                                                                                                      |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1FN   | Fotos, amenidades, mensagens e referências em linhas próprias, sem listas em colunas. Embedding é um valor do domínio especializado pgvector, não uma coleção de entidades de negócio.         |
| 2FN   | Textos traduzidos dependem do par entidade/idioma; a ordem da citação depende do par mensagem/fragmento. Não há atributos dependentes de apenas parte dessas PKs compostas.                    |
| 3FN   | Reserva não repete dados do cliente ou do tipo; acomodação não repete características da categoria; fragmento não repete título/URL do documento; mensagem não replica metadados da evidência. |

Dependências principais: `codigo_idioma → nome_nativo`; `usuario_id → nome, email, perfil`; `tipo_id → capacidade, preço`; `(tipo_id, idioma) → nome, descrição`; `amenidade_id → tipo_id, código`; `(amenidade_id, idioma) → nome, descrição`; `acomodacao_id → número, tipo_id`; `reserva_id → cliente, unidade, datas, diária, estado`; `documento_id → título, origem, idioma, coleta`; `(documento_id, ordem) → fragmento`; `(mensagem_id, fragmento_id) → ordem da citação`.

Cada tradução ocupa uma linha identificada pela entidade e pelo idioma. Capacidade, preço e vínculo da amenidade com o tipo ficam apenas nas tabelas-base. Amenidades homônimas em tipos diferentes não compartilham identidade global. Documentos RAG já têm idioma próprio e representam conteúdos coletados, não rótulos de catálogo; suas evidências e mensagens históricas não são convertidas em tabelas de tradução.

Diária contratada é um fato histórico distinto do preço corrente; valor do pagamento é um fato financeiro; auditoria registra eventos, não outra cópia do estado atual. Embeddings são representações derivadas persistidas para busca especializada. Não armazenar total calculável da reserva ou data de expiração do chat como fontes de verdade redundantes.

## 7. Rastreabilidade dos requisitos

### Funcionais

| Requisito       | Suporte                                                                   |
| --------------- | ------------------------------------------------------------------------- |
| RF-001          | Tipo, fotos, tradução do tipo e unidades                                  |
| RF-002          | Reserva, preço contratado e exclusão de sobreposição                      |
| RF-003          | Pagamento e cobranças PIX                                                 |
| RF-004          | Consulta por cliente com autorização                                      |
| RF-005 / RF-006 | Usuário, perfil e hash de senha                                           |
| RF-007          | Recuperação de senha + envio via Resend                                   |
| RF-008          | Confirmação de reserva + envio via Resend                                 |
| RF-009 / RF-012 | Cancelamento autorizado e auditado                                        |
| RF-010 / RF-011 | Perfil recepcionista, consulta e confirmação                              |
| RF-013 / RF-014 | Estados e timestamps reais de entrada/saída                               |
| RF-015          | Catálogo, amenidades com traduções e documentos de acomodações/amenidades |
| RF-016 / RF-017 | Documentos de políticas, turismo e serviços                               |
| RF-018          | Mensagem → citação → fragmento → documento com origem                     |
| RF-019          | Estado escalado, responsável opcional e auditoria                         |

### Não funcionais

| Requisito                      | Suporte e limite                                                                                                      |
| ------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| RNF-001 — até 5 s              | Índice vetorial e consultas limitadas; medir ponta a ponta incluindo geração.                                         |
| RNF-002 — dados reais          | Curadoria, origem identificável e conteúdo coletado preservado. URL/vetor não garantem veracidade.                    |
| RNF-003 — menor privilégio     | Perfil, propriedade, autorização e/ou RLS; restringir credenciais, conversas e auditoria.                             |
| RNF-004 — 99,9%                | Infraestrutura, backups, failover e monitoramento; ERD não garante disponibilidade.                                   |
| RNF-005 — fallback             | Roteamento de provedores na aplicação, sem entidade adicional.                                                        |
| RNF-006 — 10.000 simultâneos   | Pool, índices, paginação e testes de carga; não 10.000 conexões ao banco.                                             |
| RNF-007 — auditoria/telemetria | Eventos persistidos e logs técnicos correlacionados, sem senhas/tokens/payloads pessoais indiscriminados.             |
| RNF-008 — PT/EN                | idiomas e tabelas de tradução do catálogo, FKs de idioma no usuário/chat/documentos, interface e templates no código. |
| RNF-009 — mobile first         | Interface, sem entidade adicional.                                                                                    |
| RNF-010 — LGPD                 | Minimização, controle de acesso, criptografia e política de retenção/eliminação; esquema não certifica conformidade.  |
| RNF-011 — 30 min               | Prazo derivado e validação atômica antes de aceitar mensagem, sem dependência de job.                                 |

Índices previstos além de PK/UK: FKs usadas em junções, reserva `(cliente_id, criado_em)`, conversa `(cliente_id, iniciada_em)`, mensagem `(conversa_id, enviada_em, id)`, citação `(fragmento_id)`, auditoria por reserva/conversa nas especializações, com junção à base pelo ID para consultar o instante, além do índice vetorial. PostgreSQL não indexa FKs automaticamente. Não duplicar índices já cobertos por chaves.

**Desativação pendente de alinhamento:** `desativado_em` foi retirado do ERD; isso não define, por si só, a remoção da capacidade de desativação. Confirmar seu escopo e representação antes da implementação. Desativar usuário não equivale a eliminá-lo pela LGPD. Definir retenção, anonimização/eliminação e atendimento de direitos, abrangendo banco, logs, provedor de e-mail e backups. Não usar cascatas indiscriminadas sobre reservas, pagamentos ou evidências citadas.

## 8. Validação lógica por cenários

Revisão de mesa contra classes, glossário e requisitos. **Não são testes SQL executados**: constraints, autorização e transações ainda precisam ser implementadas e testadas.

| Cenário                                                                  | Resultado esperado                                                                                                     |
| ------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| Cadastro repete e-mail com caixa diferente                               | Rejeitado pela unicidade canônica.                                                                                     |
| Cadastro público solicita perfil recepcionista                           | Rejeitado; usuário com perfil inadequado também não pode ser vinculado como cliente/responsável.                       |
| Duas unidades do mesmo tipo                                              | Aceitas, sem duplicar preço/capacidade.                                                                                |
| Mesmo código de amenidade em dois tipos                                  | Aceito; repetição do código dentro do mesmo tipo é rejeitada.                                                          |
| Código de idioma inexistente em usuário, conversa, documento ou tradução | Rejeitado pela FK para idiomas.                                                                                        |
| Excluir idioma referenciado                                              | Rejeitado, sem apagar dados dependentes.                                                                               |
| Cadastrar duas linhas com o mesmo código de idioma                       | Rejeitado pela PK de idiomas.                                                                                          |
| Segunda tradução da mesma entidade em inglês                             | Rejeitada pela PK composta entidade/idioma.                                                                            |
| Cadastro de tipo/amenidade sem tradução inglesa                          | Rejeitado ao final da operação transacional, não por FK isolada.                                                       |
| Excluir a única tradução inglesa de um tipo/amenidade                    | Rejeitado pela validação de completude.                                                                                |
| Consultar o catálogo em inglês                                           | Retorna a linha com o código definido para inglês, preservando os mesmos IDs, capacidade e preço.                      |
| Entrada igual ou posterior à saída                                       | Rejeitada.                                                                                                             |
| Reservas concorrentes sobrepostas na mesma unidade                       | Uma é rejeitada pela exclusão GiST.                                                                                    |
| Saída dia 12 e outra entrada dia 12                                      | Aceitas pelo intervalo semiaberto.                                                                                     |
| Cancelar e reservar novamente o período                                  | Aceito após cancelamento.                                                                                              |
| Três noites a R$ 200; catálogo muda para R$ 250                          | Total contratado permanece R$ 600.                                                                                     |
| Segundo pagamento para a mesma reserva                                   | Rejeitado; outra cobrança do pagamento existente é permitida.                                                          |
| Webhook repetido                                                         | Não duplica confirmação financeira, por processamento idempotente.                                                     |
| Check-out sem check-in                                                   | Rejeitado pelas regras de transição.                                                                                   |
| Cliente consulta reserva de terceiro                                     | Negado pela autorização/RLS.                                                                                           |
| Token expirado ou consumido simultaneamente                              | Expirado é rejeitado; no máximo um consumo válido.                                                                     |
| Resend falha ou aplicação cai antes do envio                             | Reserva permanece confirmada; falha detectada permite retentativa, mas queda não tem recuperação automática garantida. |
| Conversa escalada sem atendente                                          | Aceita, aguardando atribuição.                                                                                         |
| Recepcionista não responsável envia mensagem                             | Rejeitado; transferência prévia permite o novo responsável.                                                            |
| Mensagem chega exatamente após 30 min sem atividade                      | Rejeitada mesmo que o status persistido ainda seja ATIVA.                                                              |
| Cliente insere citação                                                   | Rejeitado pela regra de autoria.                                                                                       |
| Atualizar política citada                                                | Novo documento ativo; antigo preservado e desativado, sem quebrar a citação.                                           |
| Excluir fragmento citado                                                 | Rejeitado pela FK restritiva.                                                                                          |
| Evento sem especialização ou presente nas duas especializações           | Rejeitado ao final da transação; PKs/FKs isoladas não bastam.                                                          |
| Tipo RESERVA com especialização de conversa                              | Rejeitado por inconsistência entre discriminador e subtipo.                                                            |
| Operação audita reserva e conversa                                       | Dois eventos distintos com o mesmo `correlacao_id`.                                                                    |
| Inserção da especialização falha                                         | Transação reverte a base e a ação auditada, sem evento incompleto.                                                     |
| Vetor com dimensão incorreta ou modelo diferente                         | Dimensão rejeitada pelo tipo; modelo incorreto rejeitado pela ingestão.                                                |

**Conclusão:** o modelo mantém as distinções essenciais das classes e a cobertura funcional, com limitações explícitas para e-mail e decisões de negócio pendentes. Não introduz extensibilidade sem requisito. A implementação deve comprovar as regras no PostgreSQL/aplicação e os RNFs por testes próprios, especialmente concorrência, carga e tempo de resposta do agente.
