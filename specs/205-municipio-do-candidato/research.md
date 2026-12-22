# Research: Município do candidato na inscrição

Nenhum `NEEDS CLARIFICATION` ficou no contexto técnico. As decisões de produto estão na
[spec](spec.md) (D-001 a D-009). Aqui ficam as escolhas de desenho, em `R-NNN`.

## R-001 — A forma publicada é um booleano na raiz

**Decision**: chave de raiz `requestsResidenceMunicipality`, sempre presente, `true` ou `false`. Os degraus
anteriores se elevam para `false`.

**Rationale**: `false` é verdade sobre todo Edital antigo, que não perguntava. A escolha tem dois valores e
nenhum parâmetro. Um objeto com escopo seria preparar um terceiro nível que a D-001 recusou.

**Alternatives considered**: `null | {"scope": …}` (a forma do Requerimento, que tem dois campos; aqui não há
o segundo); chave ausente quando "Não" (duas formas para o mesmo fato).

## R-002 — O número da versão do conteúdo se fixa na integração

**Decision**: a próxima versão livre quando esta feature entrar. Hoje a `main` está na 29, e a `204` reserva a
30. Se a 205 entrar antes, combina-se com a `204` quem ocupa a 30; quem entrar depois renumera o seu degrau, a
sua fixture e o seu teste.

**Rationale**: dois degraus com o mesmo número são um conflito que o merge não acusa em todos os arquivos.

## R-003 — Comando próprio, e não a gravação do rascunho

**Decision**: `editais/application/residencia.py`, no molde de `editais/application/teto.py`: permissão
`edital:elaborar`, trava, só em elaboração, revisão esperada, mesmo valor não grava nem audita.

**Rationale**: é coluna de raiz, que a gravação do rascunho não carrega. É a razão do limite de inscrições e do
Requerimento.

**Alternatives considered**: juntar ao comando do Requerimento (a trilha diria "Requerimento" para outro
assunto).

## R-004 — Quatro colunas na Inscrição

**Decision**: `residencia_especie` (`""`, `MUNICIPIO`, `EXTERIOR`, `NAO_INFORMADA`), `residencia_codigo_ibge`,
`residencia_municipio` e `residencia_uf`, com uma restrição de banco que liga a espécie aos outros três.

**Rationale**: a resposta é uma por inscrição e muda com ela. O gatilho da inscrição enviada compara a linha
inteira, e por isso as colunas já nascem protegidas (FR-10917). A espécie vazia é o "não perguntado" do
FR-10918.

**Alternatives considered**: `ValorDeFato` (existe para a classificação, só data e inteiro); tabela própria
(gatilho, privilégio e junção para quatro valores); só o código do IBGE (o nome mudaria com a lista, e a
inscrição deixaria de dizer o que a pessoa viu).

## R-005 — A lista de municípios: um arquivo, dois leitores

**Decision**: um JSON versionado, com os estados pelo nome por extenso e, em cada um, código e nome dos
municípios, em `backend/processo_seletivo/shared/static/shared/municipios.json`. O domínio o lê uma vez por
processo, em `shared/municipios.py`. O navegador o baixa como estático para o seletor.

**Rationale**: cerca de 49 KB comprimidos. Um arquivo só evita que o servidor recuse o que o navegador
sugeriu. O navegador baixa a lista inteira, de modo que o estado de residência não aparece em endereço
nenhum, como a `029` já exige para o CEP (FR-401).

**Alternatives considered**: tabela com carga própria (mais um passo de implantação, e a base de CEP mostra o
custo); consulta por estado ao servidor (o estado iria no endereço, e falharia com rede ruim); lista dentro da
página (140 KB em cada abertura).

## R-006 — O município é um seletor que depende do estado

**Decision** (revista pelo usuário em 22/12/2026): `portal/municipio.js` troca o campo de texto por um `select`
só com os municípios do estado escolhido. Sem estado, o seletor fica fechado, com "Escolha o estado primeiro".
"Moro fora do Brasil" e "Prefiro não informar" são opções do seletor de estado, e escondem o município. A lista
é baixada quando há estado escolhido: na troca ou ao abrir a página já respondida.

**Rationale**: a pessoa vê que há uma lista e não tem o que errar. O campo de texto continua sendo o que o
servidor manda: sem script, ou se a lista não carregar, a pessoa digita e o servidor confere (FR-10915). Texto
que não está na lista não é trocado, para a recusa não falar de um nome que sumiu (FR-10914). Sem script, o
município digitado junto de "Prefiro não informar" é ignorado, e não recusado.

**Redação anterior**: campo de texto com `datalist`, escolhido porque um `select` chega a 853 municípios em
Minas Gerais. Nada na tela dizia que havia sugestões, e o jeito de mostrá-las varia entre navegadores. A rolagem
longa nos estados grandes é o custo aceito.

**Alternatives considered**: `datalist` (acima); componente próprio de busca, com teclado e leitor de tela por
nossa conta.

## R-007 — Uma função só para a declaração mais recente

**Decision**: `requerimentos/application/residencia.py::declaracao_mais_recente(identity_subject)`
compara a última inscrição com resposta e o último requerimento enviado da mesma identidade. As inscrições
valem pelo envio ou, no rascunho, pela criação; os requerimentos, pelo envio. A criação do rascunho da
inscrição e `_copiar_para_a_frente` a usam.

**Rationale**: a regra da D-003 vale nos dois sentidos. Escrita duas vezes, divergiria. `inscricoes` já chama
`requerimentos` por importação tardia para saber se falta o requerimento.

**Consequências**: o requerimento novo olha a **última** resposta dada em inscrição, de qualquer espécie. Se ela
for "Moro fora do Brasil" ou "Prefiro não informar", o preenchimento segue como antes da feature (FR-10924): não se
procura um município mais antigo por trás dela. A inscrição nova copia qualquer espécie. O município de um requerimento passa pela lista, e o que não casa é tratado como
ausência.

## R-008 — De onde o relatório lê

**Decision**: `interface/distribuicao_geografica.py`, chamado por `relatorio_do_edital.montar` dentro da mesma
leitura consistente. A população é a das inscrições enviadas e não canceladas, a mesma do resto do relatório.
Com o Requerimento na convocação ou ausente, uma consulta agrupa as colunas da inscrição. Com o Requerimento na
inscrição, lê-se o **primeiro** requerimento enviado de cada inscrição.

**Rationale**: o primeiro é o que acompanhou a inscrição; os seguintes são correções posteriores à convocação.
A omissão do Perfil é a que o relatório já calculou (`LinhaDoPerfil.omitido` e a frase dela), e não outra
conta. O Relatório consolidado chama `fatos_do_edital`, e não `montar`, e por isso não ganha consulta.

**Custo**: uma consulta a mais no Edital com "Sim", e nenhuma no Edital com "Não". O número não cresce com
Perfis nem com inscrições.

## R-009 — O filtro é um formulário de leitura

**Decision**: parâmetro `oferta=<id do Perfil>` no endereço do relatório, com seletor e botão "Mostrar". Valor
ausente ou desconhecido mostra o Edital inteiro. A emissão do PDF ignora o parâmetro.

**Rationale**: funciona sem script e o endereço pode ser guardado (FR-10928). O identificador do Perfil não é
dado pessoal.

**Alternatives considered**: todas as tabelas abertas na página (num Edital de dez cursos, seriam dez tabelas);
troca de fragmento (script para uma leitura que cabe num recarregamento).

## R-010 — O pedido ao candidato é conferido em três momentos

**Decision**: a criação do rascunho preenche; `gravar_dados` confere e grava; `submeter` exige a resposta. A
regra que diz se a pergunta existe mora num lugar só, `editais/domain/residencia.py::onde_se_pergunta`, que
devolve `INSCRICAO`, `REQUERIMENTO` ou nada a partir do conteúdo publicado.

**Rationale**: portal, comando, tela do requerimento, PDF e relatório fazem a mesma pergunta ao conteúdo. A
D-002 só se sustenta se todos derem a mesma resposta.
