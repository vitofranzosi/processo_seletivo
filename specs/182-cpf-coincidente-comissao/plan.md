# Implementation Plan: Tratamento institucional de CPF coincidente

**Branch**: `feat/182-cpf-coincidente-comissao` | **Date**: 2026-11-24 | **Spec**: [spec.md](spec.md)

**Security review**: `seguranca_avaliada_no_plano: sim`

## Summary

Manter o acesso por código no e-mail e continuar aceitando todo envio, inclusive quando outra
identidade declarou o mesmo CPF. Para Editais novos que publiquem a regra, o sistema usa CPF e data
de nascimento já congelados pela `180`, abre um caso único por `Edital + CPF normalizado`, solicita
evidência privada quando a Inscrição ainda não tiver documento adequado e oferece à comissão um
fluxo explícito de instrução, decisão e revisão.

A solução cria o módulo `coincidencias`, com atos probatórios e decisórios append-only, e uma porta
única de participação que deriva inscrições efetivas. Publicações e fluxos capazes de produzir
vantagem consultam essa porta: caso pendente impede o recorte; decisão definitiva aplica uma
Inscrição por Perfil e o teto total publicado no Edital. Nenhuma Inscrição, identidade ou decisão
anterior é apagada ou fundida.

## Technical Context

**Language/Version**: Python 3.13; HTML/CSS e JavaScript progressivo do monólito existente

**Primary Dependencies**: Django 5.2, psycopg/PostgreSQL, pytest/xdist; nenhuma dependência nova

**Storage**: PostgreSQL para estado e atos; armazenamento privado existente para PDF do candidato

**Testing**: `make lint check test-pg`; Playwright pelo extra `navegador` para a jornada demonstrável

**Target Platform**: servidor Linux; portal e gestão em navegador, inclusive 375 px

**Project Type**: monólito modular Django com páginas server-rendered

**Performance Goals**: gate com quantidade fixa de consultas; fila paginada em 50 sem N+1; até
10.000 inscrições, 500 casos e 10 identidades por caso

**Constraints**: publicação e decisões append-only; negar por padrão; CPF e nascimento não
autenticam; envio nunca é recusado pela coincidência; arquivos privados; PostgreSQL é obrigatório;
CSP proíbe estilo e script inline

## Constitution Check

*Gate aprovado antes da pesquisa e reavaliado depois do desenho.*

| Princípio | Atendimento no desenho | Resultado |
|---|---|---|
| I. Linguagem e domínio | Caso, Inscrição efetiva e substituída possuem definições únicas; efetiva não significa deferida. | Aprovado |
| II. Imutabilidade e temporalidade | Regra entra no snapshot; decisão e revisão são atos sucessores; publicações anteriores permanecem. | Aprovado |
| III. Segurança, dados e auditoria | Capacidades e escopo em toda leitura; arquivos privados; CPF/nascimento redigidos; retenção explícita. | Aprovado com P2 operacional de retenção |
| IV. Regras e consistência | Estados explícitos; prévia mostra alcance; confirmação revalida versão sob trava; efeitos derivam da regra publicada. | Aprovado |
| V. Qualidade e simplicidade | Um módulo de domínio, uma projeção de participação, testes por requisito e sem nova dependência. | Aprovado |
| VI. Jornada demonstrável | Candidato envia/entrega evidência e comissão instrui/decide pela interface; gates são observáveis. | Aprovado |

O invariante constitucional de múltiplos Perfis permanece: sem teto publicado, a mesma pessoa pode
ter uma Inscrição efetiva em cada Perfil. O módulo novo é justificado por um ciclo de vida próprio e
transversal, não por separação de serviço.

## Desenho técnico

### 1. Regra normativa e snapshot

- `RegraDeCpfCoincidente`, um-para-um com Edital em elaboração, torna a proteção explícita.
- O snapshot sobe de 25 para 26 com `coincidentCpfRule: null` na raiz e
  `identityEvidenceKind: null` nos requisitos documentais. Nulo preserva Editais anteriores.
- A publicação valida janela de evidência/revisão, canal, retenção, ordem determinística e
  compatibilidade com o cronograma. O PDF e a revisão mostram a regra.
- Retificação não ativa a regra retroativamente nesta entrega; reaproveitamento copia a regra para
  um novo Edital e remapeia eventos/documentos.

### 2. Reuso da data de nascimento da `180`

- `CandidateIdentity.data_nascimento` e `Inscricao.data_nascimento` já existem e não mudam.
- A submissão já recusa núcleo incompleto e congela nascimento no envio. A `182` lê exclusivamente
  o valor da Inscrição, preservando o valor histórico.
- Nenhuma migration de identidade ou Inscrição será criada para nascimento. Em `inscricoes`, a
  única mudança de esquema admissível é índice auxiliar de busca por `Edital + CPF`, se o plano de
  consulta demonstrar necessidade; o desenho inicial reutiliza os índices existentes e mede antes.

### 3. Detecção concorrente

- Depois de gravar o envio, a submissão chama `coincidencias.application.casos.detectar` na mesma
  transação quando a versão aceita contém a regra.
- A detecção toma advisory lock derivado de `Edital + CPF`, consulta inscrições enviadas por
  identidades distintas e cria/atualiza um caso único protegido por restrição no banco.
- Rascunho não participa. Solicitações individuais nascem idempotentemente; SMTP fica no
  despachante de avisos e não reverte o protocolo.
- Nova integrante incrementa a revisão do caso e invalida assinatura decisória que não cubra o
  universo atual.

### 4. Evidência e decisão

- Documento do Edital é reaproveitado quando o requisito publicado tem finalidade de identificação.
  Caso contrário, a identidade envia PDF pelos controles privados existentes.
- Solicitações, evidências, consultas, manifestações, decisões, conclusões, efeitos e eliminações
  são append-only. O caso operacional guarda revisão e estado derivável.
- A comissão conclui por grupos de identidades e registra separadamente a situação do CPF e a
  compatibilidade da identificação apresentada com o CPF consultado. No máximo um grupo pode ser
  compatível; os demais recebem efeito administrativo próprio, sem conclusão de fraude.
- A prévia exige conclusão para todo o universo e mostra efeitos. A confirmação rederiva sob trava,
  recusa revisão obsoleta e grava a versão consolidada da regra.
- Entre identidades compatíveis, por grupo de mesma pessoa vence a mais recente por
  `(submetida_em, protocolo)` em cada Perfil; depois, se houver teto total, vencem as `N` mais
  recentes entre as vencedoras de Perfil. Inscrição incompatível fica sem efeito por
  incompatibilidade de identificação.

### 5. Fonte única e gates

- `coincidencias.application.participacao` oferece `aferir`, `exigir_estavel` e
  `inscricoes_efetivas`, com pendências, efetivas, substituídas, sem efeito por incompatibilidade,
  decisões e assinatura canônica.
- A relação de recebidas aguarda o gate, mas lista todas as enviadas. Preliminar/homologação mostram
  substituída e sem efeito por incompatibilidade como situações próprias, sem inventar Resultado
  de Etapa.
- Distribuição, avaliação, resultado, classificação, sorteio, recurso, ocupação e convocação chamam
  a mesma porta no ponto em que congelam ou confirmam seu universo.
- Revisão tardia altera a assinatura e bloqueia o próximo ato até sucessão/correção pelo mecanismo
  próprio da cadeia. A feature não cria um mecanismo universal de reescrita.

### 6. Interfaces e comunicação

- O candidato chega à solicitação por sua Inscrição, nunca por ID bruto de caso. Vê apenas prazo,
  próprios arquivos, comprovante e próprio efeito.
- A fila da comissão é por Edital, paginada, ordenada por prazo/marco. O detalhe reúne evidências,
  consulta, avisos, manifestações, prévia e decisão.
- A publicação não depende de comissão já constituída. Caso sem presidência ativa aparece em
  “Minhas atividades” do Gestor e pode ser tratado por ele; com presidência, a lista pessoal passa
  a ela. O Centro do Edital mantém caminho autorizado para a fila em ambos os estados.
- A abertura envia aviso operacional neutro depois do commit à presidência ou, em contingência, aos
  Gestores, sempre também à caixa institucional. A mensagem não leva PII nem endereço direto do caso,
  e falha de um destinatário não impede os demais nem volta à transação da Inscrição.
- Aviso usa texto neutro e acesso normal, sem token, CPF ou dado alheio. A origem nova reutiliza
  `despachar_avisos` e seu histórico de tentativas.
- A interface reusa tokens, cartões, selos, tabela responsiva, formulários e confirmações atuais;
  estilo novo fica em folha externa específica, compatível com CSP.

## Matriz de consumidores

| Cadeia | Ponto protegido | Evidência esperada |
|---|---|---|
| Publicação das inscrições | prévia e confirmação | recebidas completas; preliminar/homologação sem efeito duplicado |
| Sorteio | relação e prévia | participante único por Perfil e teto |
| Distribuição/avaliação | montagem, abertura e deliberação | substituída ou incompatível não recebe trajetória independente |
| Resultado | prontidão, ocorrência e consolidação | universo igual ao da projeção central |
| Classificação | cálculo e emissão | substituída ou incompatível não reaparece |
| Recurso | interposição contra resultado | segue ato vigente, não CPF diretamente |
| Ocupação | emissão/aplicação | participação não ocupa duas vagas |
| Convocação | seleção e confirmação | convocado pertence ao recorte vigente |

## Segurança e privacidade

Ativos: CPF, nascimento, documentos, consulta cadastral, decisão, e-mail, sessão e atos. Atores:
candidato, atacante externo, conferente, gestor da comissão, gestão fora de escopo, despachante e
público. Fronteiras: navegadores, aplicação, storage privado, PostgreSQL, correio e consulta manual.

- Análise exige `pode_conferir_documentos` cobrindo todos os Perfis do caso; decisão/revisão exige
  `pode_gerir_comissao`. Manipulação de ID fora do escopo responde 404.
- Formulários usam POST/CSRF; confirmação usa revisão, assinatura e idempotência.
- A confirmação exige compatibilidade explícita, coerente dentro de cada grupo, e recusa mais de um
  grupo compatível. O efeito incompatível integra a assinatura e a porta central de participação.
- PDF: validação de extensão, assinatura, tamanho e hash; nome opaco; `private, no-store`, `nosniff`
  e CSP `sandbox`; nenhuma URL pública.
- Logs e métricas usam UUIDs e contagens, nunca CPF, nascimento, arquivo original ou token.
- Prazo de guarda é obrigatório na regra, sem default técnico. Comando idempotente elimina bytes
  após encerramento + prazo e preserva ato, hash e metadados mínimos.

### Findings residuais

| Prioridade | Finding | Owner | Condição |
|---|---|---|---|
| P2 | Política institucional de retenção e backups ainda precisa existir fora do código. | Proteção de dados/administração | Antes de dados reais/produção |
| P2 | Volume abusivo pode pressionar comissão e calendário. | Produto/operação | Monitorar 500 casos e definir contingência |
| P2 | PDF ativo depende também do comportamento dos navegadores homologados. | Desenvolvimento/segurança | Ensaio local; forçar anexo se necessário |
| P2 | Revisão tardia atravessa cadeias normativas distintas. | Domínio | Testar sucessor/bloqueio em cada cadeia |
| P3 | “Efetiva” pode ser confundida com deferida/habilitada. | Produto/desenvolvimento | Guardião de vocabulário e revisão de telas |

Nenhum P0/P1 está aberto no plano. A revisão detalhada está em [seguranca.md](seguranca.md).

## Interface Design Brief

**Intent**: resolver pendência com serenidade, tornar alcance visível antes do ato e não acusar o
candidato. **Palette**: tokens institucionais existentes; azul para ação, âmbar para pendência,
verde para concluído, vermelho somente para recusa/risco, cinzas para metadados. **Depth**: plana,
com cartões e bordas atuais. **Surfaces**: fila, dossiê, confirmação de alcance, ação na Inscrição e
comprovante. **Typography**: Edital Sans e escala vigente. **Spacing**: grade e medidas atuais da
gestão/portal.

Assinatura reutilizável: “pendência → evidências → decisão”, sempre com prazo e próximo passo.
Defaults genéricos substituídos: tabela sem prioridade, confirmação modal sem alcance e rótulo
acusatório de “duplicidade”. Conceitos do domínio: Edital, Inscrição, comissão, evidência, decisão,
revisão. As cinco cores vêm dos estados operacionais já usados no produto, sem paleta paralela.

## Project Structure

```text
backend/processo_seletivo/coincidencias/
├── application/          # caso, instrução, decisão, participação, avisos e revisão
├── domain/               # estados, efeitos e autorização
├── interface/            # views, forms e entrega privada
├── management/commands/  # eliminação autorizada de bytes
├── migrations/
├── models.py
├── storage.py
└── urls.py

specs/182-cpf-coincidente-comissao/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
├── quickstart.md
├── seguranca.md
└── tasks.md
```

Integrações estreitas permanecem nos módulos donos do ato: `editais`, `publicacoes`, `inscricoes`,
`avisos`, `divulgacao`, `avaliacoes`, `resultados`, `classificacao`, `sorteios`, `recursos`,
`ocupacao`, `convocacao`, `portal`, `interface` e `seguranca`.

## Complexity Tracking

| Decisão | Justificativa | Alternativa recusada |
|---|---|---|
| Novo módulo transversal | Caso, evidência, decisão e revisão possuem ciclo próprio e vários consumidores. | Espalhar estados em `inscricoes` e repetir regra em cada consumidor |
| Atos append-only + agregado operacional | Preserva história e permite fila eficiente. | Reescrever uma única linha de “decisão atual” |
| Assinatura do recorte | Impede confirmação de prévia envelhecida. | Conferir somente status no momento da tela |
| Gates em vários comandos | Cada cadeia tem ato próprio e a publicação das inscrições é opcional. | Confiar em um gate único na publicação |
