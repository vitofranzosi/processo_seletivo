# Research: Tratamento institucional de CPF coincidente

## R1 — A data de nascimento é capacidade existente

**Decision**: reutilizar `CandidateIdentity.data_nascimento` e `Inscricao.data_nascimento` da spec
`180`, sempre lendo o valor congelado na Inscrição.

**Rationale**: o núcleo atual já pede nome, CPF e nascimento em "Seus dados" e o envio já congela a
data. Outra captura criaria divergência e migrations conflitantes.

**Alternatives considered**: campo próprio do caso; coleta apenas em Edital com regra; backfill de
inscrições antigas. Todas foram recusadas.

## R2 — CPF declarado abre caso, nunca bloqueia nem decide

**Decision**: detectar somente após o segundo envio por identidade distinta; aceitar o protocolo
antes da instrução; nenhuma unicidade de CPF no banco.

**Rationale**: CPF é conhecido por terceiros. Bloquear a segunda pessoa permite reserva maliciosa e
contradiz a FR-064 da `010`.

**Alternatives considered**: primeiro/último envio automático; CPF único; bloquear até documento.

## R3 — Regra publicada e compatibilidade

**Decision**: modelo estruturado ligado ao Edital em elaboração, serializado no snapshot 26;
Editais sem regra permanecem com `null` e não são alterados retroativamente.

**Rationale**: a regra afeta direitos e deve existir antes da participação; publicação é imutável.

**Alternatives considered**: variável global; texto livre; ativação automática em Editais antigos.

## R4 — Um caso por Edital e CPF normalizado

**Decision**: restrição única `(edital, cpf_normalizado)` e lock consultivo com a mesma chave durante
a detecção, além da transação do envio.

**Rationale**: duas submissões simultâneas não podem criar casos ou solicitações paralelas.

**Alternatives considered**: `get_or_create` sem trava; lock por identidade; fila assíncrona.

## R5 — Ciclo explícito, atos imutáveis

**Decision**: o caso guarda estado operacional/revisão; solicitação, evidência, consulta,
manifestação, decisão, efeito e eliminação são registros append-only.

**Rationale**: decisão afeta direitos e revisão deve suceder, não reescrever.

**Alternatives considered**: flags booleanas; JSON único mutável; apagar decisão revista.

## R6 — Reaproveitar documento somente por classificação estruturada

**Decision**: `DocumentoExigido` ganha finalidade de evidência de identidade. Texto/nome semelhante
não basta. A referência preserva o arquivo único.

**Rationale**: evita duplicidade de bytes e inferência frágil sobre documentos normativos.

**Alternatives considered**: procurar “RG” no nome; pedir sempre outra cópia; copiar bytes.

## R7 — Evidência adicional é opcional para o protocolo

**Decision**: solicitação aparece durante/depois do envio; falta de arquivo mantém o caso pendente,
mas não invalida a Inscrição nem impede decisão humana.

**Rationale**: concilia a instrução antecipada com o prazo curto e evita que terceiro bloqueie o
titular omitindo documento.

**Alternatives considered**: upload obrigatório; decisão automaticamente inconclusiva.

## R8 — Consulta à Receita é manual

**Decision**: registrar resultado, instante e referência informados pela comissão; nenhuma chamada
externa, scraping ou captcha no produto.

**Rationale**: é a autorização disponível e mantém a integração Gov.br/Receita fora do incremento.

**Alternatives considered**: automação sem contrato; tratar comprovante como autenticação.

## R9 — Decisão em três eixos

**Decision**: conclusão da relação por grupo de pessoa, situação do CPF (`CONFIRMADO`, `INCORRETO`,
`CONTESTADO`, `POSSIVEL_USO_INDEVIDO`) e compatibilidade da identificação (`COMPATIVEL`,
`INCOMPATIVEL`) são registros separados.

**Rationale**: CPF errado não prova pessoas distintas, possível uso indevido não prova fraude e a
situação narrativa, sozinha, não determina se a inscrição pode produzir vantagem.

**Alternatives considered**: um enum global; booleano duplicado/não duplicado.

## R10 — Efeito determinístico da última Inscrição

**Decision**: no máximo um grupo pode ser compatível. Dentro dele, selecionar por
`(submetida_em, protocolo)`; primeiro uma por Perfil, depois aplicar
`max_inscricoes_por_candidato` às vencedoras. Inscrições de grupos incompatíveis ficam sem efeito
por incompatibilidade de identificação.

**Rationale**: cumpre a regra do Edital e impede escolha depois de conhecer nota ou posição.

**Alternatives considered**: comissão escolher; primeira inscrição; melhor resultado; manter
simultaneamente efetivos grupos distintos que declararam o mesmo CPF.

## R11 — Inscrição permanece enviada

**Decision**: não mudar `Inscricao.status`; materializar efeito separado e derivar a situação
vigente da última decisão.

**Rationale**: a relação de recebidas prova o envio, e o gatilho já torna a enviada imutável.

**Alternatives considered**: cancelar, apagar ou transferir titularidade.

## R12 — Uma porta de participação

**Decision**: `participacao.aferir/exigir_estavel/inscricoes_efetivas` é o único contrato usado por
consumidores; retorna assinatura canônica do recorte.

**Rationale**: evita interpretações divergentes entre sorteio e processos sem sorteio.

**Alternatives considered**: filtros locais de CPF; sinal em cada módulo; tabela global de pessoa.

## R13 — Gates nos pontos de congelamento/ato

**Decision**: cada cadeia verifica a porta central antes de congelar ou confirmar seu universo; a
relação de recebidas lista todas as enviadas, embora sua confirmação aguarde estabilidade.

**Rationale**: a publicação é opcional e não pode ser o único gate.

**Alternatives considered**: gate somente no sorteio ou somente na relação publicada.

## R14 — Revisão tardia bloqueia o próximo ato

**Decision**: nova decisão muda a assinatura; atos já publicados permanecem e a cadeia exige seu
sucessor/correção própria antes de avançar.

**Rationale**: não existe reescrever publicação; um mecanismo universal esconderia semânticas
distintas.

**Alternatives considered**: recálculo silencioso; apagar sorteio/classificação; ignorar revisão.

## R15 — Avisos reutilizam a infraestrutura da `066`

**Decision**: nova origem `COINCIDENCIA`, despacho assíncrono existente, texto fixo neutro e reenvio
motivado/idempotente.

**Rationale**: não acopla SMTP à submissão e reutiliza tentativas/observabilidade.

**Alternatives considered**: envio síncrono; anexo; link autenticador; fila nova.

## R16 — PDF privado reutiliza controles existentes

**Decision**: somente PDF, tamanho/assinatura/hash, nome opaco e armazenamento privado; entrega com
autorização, `no-store`, `nosniff` e `sandbox`.

**Rationale**: mesma classe de risco de documentos da Inscrição, sem dependência nova.

**Alternatives considered**: URL pública assinada; JPEG nesta entrega; antivírus sem infraestrutura.

## R17 — Retenção sem prazo inventado

**Decision**: dias de guarda obrigatórios na regra; comando idempotente elimina bytes após
encerramento + prazo, preservando ato, hash e metadados.

**Rationale**: prazo é decisão institucional, e histórico decisório deve sobreviver ao descarte.

**Alternatives considered**: guardar para sempre; apagar linha; default técnico.

## R18 — Capacidades existentes com escopo estrito

**Decision**: análise por `pode_conferir_documentos` cobrindo todos os Perfis; decisão/revisão por
`pode_gerir_comissao`; candidato somente pelo próprio `identity_subject`.

**Rationale**: evita papel novo sem abrir dados transversais a membro parcialmente alocado.

**Alternatives considered**: qualquer membro; permissão de publicar; autorização apenas na UI.

## R19 — Concorrência entre envio e atos posteriores

**Decision**: envio e detecção ocorrem atomicamente; confirmações revalidam revisão/assinatura sob
trava exclusiva no Processo. Prévia velha é recusada.

**Rationale**: uma nova Inscrição não pode atravessar silenciosamente um ato coletivo.

**Alternatives considered**: timestamp aproximado; cache; aceitar e corrigir depois.

## R20 — Interface preserva o sistema visual

**Decision**: reusar folhas, componentes, tipografia e estados existentes; folha externa apenas para
composição específica. Mensagem pública é “ação necessária”, não “duplicidade” ou “fraude”.

**Rationale**: consistência, CSP e prevenção de acusação indevida.

**Alternatives considered**: painel visual paralelo; CSS inline; modal que oculta alcance.
