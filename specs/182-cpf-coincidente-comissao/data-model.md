# Data Model: Tratamento institucional de CPF coincidente

Todos os atos decisórios e probatórios são append-only. O caso é o único agregado operacional
mutável e sua revisão protege concorrência. CPF completo e nascimento nunca entram em auditoria.

## Entidades novas

### RegraDeCpfCoincidente

Um-para-um com `Edital`: eventos de evidência/revisão, canal institucional, instruções públicas,
prazo de guarda e versão. É editável somente enquanto a norma pode ser composta; publicação congela
o snapshot. A presença ativa a feature.

### CasoDeCpfCoincidente

Chave única `Edital + CPF normalizado`; guarda revisão, instante de detecção e marcadores de estado
operacional. Não representa pessoa civil. Pode conter várias identidades e Perfis.

### IntegranteDoCaso

Liga caso, identidade e Inscrição enviada; única por caso/Inscrição. Congela ordem de ingresso no
caso sem copiar CPF, nome ou nascimento.

### SolicitacaoDeEvidencia

Uma por caso/identidade; prazo, estado e motivo. Pode apontar para documento já exigido ou aguardar
evidência adicional. Nunca condiciona o protocolo da Inscrição.

### EvidenciaDeIdentificacao

Append-only. Ou referencia documento privado existente da Inscrição, ou guarda caminho opaco,
SHA-256, tamanho, tipo e instante do PDF adicional. Bytes ficam no armazenamento privado.

### AcessoAEvidencia

Append-only. Registra ator, evidência, finalidade e instante de visualização/cópia; não guarda
conteúdo, CPF ou nascimento.

### ConsultaCadastral

Append-only. Registra ator, instante, resultado categórico, referência de autenticidade e evidências
consideradas. A consulta externa é manual.

### ManifestacaoDoCaso

Append-only. Remetente declarado, recebido em, resumo, anexos admitidos, responsável pelo registro e
tempestividade. O candidato não lê manifestação alheia.

### DecisaoDeCoincidencia

Append-only. Caso, revisão coberta, decisão anterior opcional, ator, motivo, limitações, versão da
regra, assinatura do universo e instante. Revisão cria sucessora; nunca atualiza a anterior.

### ConclusaoDeIdentidade

Append-only, filha da decisão. Agrupa integrantes reconhecidas como mesma pessoa ou registra pessoas
distintas; guarda situação categórica do CPF e compatibilidade da identificação separadamente.
`COMPATIVEL` significa que a identidade apresentada corresponde ao CPF consultado;
`INCOMPATIVEL`, que não corresponde. Todas as integrantes do mesmo grupo precisam concordar e no
máximo um grupo do caso pode ser compatível.

### EfeitoDaInscricao

Append-only, filho da decisão. Para cada Inscrição: `EFETIVA`,
`SUBSTITUIDA_POR_ENVIO_POSTERIOR` ou `SEM_EFEITO_IDENTIFICACAO_INCOMPATIVEL`, fundamento (unicidade
no Perfil, teto ou incompatibilidade) e posição na ordem. Não altera `Inscricao.status`.

### EliminacaoDeEvidencia

Append-only. Evidência, responsável, instante, motivo e resultado. Remove apenas bytes e preserva
hash, metadados e decisão.

## Entidades existentes alteradas

### DocumentoExigido

Ganha finalidade estruturada de evidência de identificação, serializada no snapshot. A finalidade
não muda a validade do documento para outros requisitos.

### Edital

Relaciona-se opcionalmente à regra enquanto Editais anteriores precisam permanecer compatíveis. O
snapshot 26 contém `coincidentCpfRule` e os documentos contêm `identityEvidenceKind`.

### Inscricao e CandidateIdentity

Sem campo novo para nascimento. `Inscricao.data_nascimento`, introduzido pela `180`, é a fonte
histórica usada na conferência. A Inscrição enviada continua imutável.

### Aviso

Ganha origem/evento de coincidência, preservando destinatário congelado, tentativas e despacho
existentes.

### PublicacaoDasInscricoes

Guarda a assinatura da participação conferida para impedir confirmação de prévia envelhecida.

## Transições

O estado do caso é derivado dos atos vigentes:

`DETECTADO → AGUARDANDO_EVIDENCIA → EM_ANALISE → AGUARDANDO_MANIFESTACAO → DECIDIDO → DEFINITIVO`

Uma manifestação/revisão tempestiva leva `DECIDIDO|DEFINITIVO → EM_REVISAO → DECIDIDO`. Nova
integrante incrementa a revisão e torna decisão anterior insuficiente para liberar gate. Ausência de
evidência não é estado terminal.

## Restrições e índices

- único caso por `(edital_id, cpf_normalizado)`;
- única integrante por `(caso_id, inscricao_id)`;
- única solicitação por `(caso_id, identity_subject)`;
- uma decisão vigente por caso/revisão, garantida por chave/condição e confirmação transacional;
- índices por Edital, revisão, prazo e referências de atos; nenhum índice público por nascimento;
- tabelas de atos entram na política append-only e recebem trigger e ausência de UPDATE/DELETE.

## Migrations previstas

- `coincidencias/0001_initial.py` — módulo, restrições, índices e gatilhos append-only;
- `editais/0033_finalidade_de_identificacao.py`;
- `avisos/0005_origem_coincidencia.py`;
- `divulgacao/0006_cpf_coincidente.py`.

Não criar migration em `identidade` ou `inscricoes` para data de nascimento: `0005` e `0009` já
existem na `main` pela spec `180`.
