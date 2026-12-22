# Feature Specification: Município do candidato na inscrição

**Feature Branch**: `claude/gps-address-collection-config-18d4f4`, sobre a `main` em `fa4268be`

**Created**: 2026-12-22

**Status**: Draft

**Input**: o parecer
[`doc/parecer-localizacao-do-candidato-2026-12-22.md`](../../doc/parecer-localizacao-do-candidato-2026-12-22.md),
aprovado pelo usuário em 22/12/2026 com dois acréscimos: a leitura por curso ou oferta e a garantia de
que o candidato não responde à mesma pergunta duas vezes.

> **Faixa de identificadores.** Esta spec abre em **FR-10900**, **SC-4700** e **UX-2600**. O teto foi
> medido em 22/12/2026 na `main`, nas worktrees desta máquina e nos PRs abertos: a `204` para no
> requisito dez mil oitocentos e trinta e um, no critério quatro mil seiscentos e seis e na diretriz
> dois mil quinhentos e três. A pasta `205` não existe em nenhum desses lugares.
>
> **Como esta spec cita outras.** Um requisito de outra feature é citado pelo identificador e pela
> feature. Uma decisão de outra feature é citada pelo assunto, nunca pelo número.

---

## Por que esta feature existe

O Ifes não sabe de onde vêm os inscritos nos seus Editais. A inscrição guarda nome, CPF, e-mail,
telefone opcional e data de nascimento. O endereço só aparece no Requerimento de Matrícula, que muitos
Editais pedem apenas aos convocados.

Esta feature permite que um Edital pergunte o **município e o estado** em que o candidato reside, e
mostra o resultado somado, no Edital inteiro e em cada curso ou oferta. O padrão continua sendo não
perguntar. O endereço completo não entra: ele já existe no Requerimento, e nenhum Edital da amostra o
usa na inscrição.

---

## Clarifications

### Session 2026-12-22

Decisões do usuário sobre o parecer, que não se reabrem aqui:

- Q: Quantas opções de coleta? → A: **Duas**: não perguntar (padrão) ou perguntar município e estado.
  Sem endereço completo (D-001).
- Q: O responsável escolhe se é obrigatório? → A: **Não.** A pessoa responde, e "Prefiro não informar" é
  uma das respostas (D-001).
- Q: A configuração muda depois da publicação? → A: **Não** (D-007).
- Q: E quando o Requerimento é pedido na inscrição? → A: O dado vem dele, e **o candidato nunca responde
  à mesma pergunta duas vezes** (D-002, D-003).
- Q: O relatório mostra só o Edital inteiro? → A: **Não.** Com vários cursos, a distribuição também se lê
  por curso ou oferta (D-005).
- Q: O dado serve para campanhas? → A: **Fora do escopo**, tratado separadamente (D-008).

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Pedir o município na composição do Edital (Priority: P1)

Quem elabora um Edital de curso presencial abre a etapa Inscrição e encontra a pergunta "Solicitar
município e estado de residência do candidato?", respondida "Não". Marca "Sim" e grava. A Revisão mostra
a escolha, e o Edital publicado diz que o dado é pedido, para que serve e que não influi na
classificação.

**Why this priority**: sem a escolha publicada, nada mais existe.

**Independent Test**: compor, publicar e ler a escolha na Revisão e no PDF, sem nenhuma inscrição.

**Acceptance Scenarios**:

1. **Given** um Edital novo, **When** a etapa Inscrição é aberta, **Then** a resposta é "Não".
2. **Given** a resposta "Sim" gravada, **When** outra etapa é gravada depois, **Then** a resposta continua
   "Sim".
3. **Given** um Edital com "Sim", **When** ele é publicado, **Then** o PDF traz a frase do pedido, com a
   finalidade.
4. **Given** um Edital com "Não", **When** ele é publicado, **Then** o PDF não menciona o assunto.
5. **Given** um Edital publicado, **When** alguém prepara uma Retificação, **Then** essa escolha não é
   oferecida, e uma tentativa direta é recusada com o motivo.

---

### User Story 2 - Informar onde moro sem perder tempo (Priority: P1)

No celular, a candidata chega a "Sua inscrição". Depois do telefone, a tela pergunta em qual estado ela
reside. Ela escolhe Espírito Santo, digita "ser" e escolhe Serra. Lê que a informação não interfere na
classificação. Na revisão, confere "Onde mora: Serra/ES" e envia. Meses depois, em outro Edital, a
resposta já vem preenchida.

**Why this priority**: é a coleta, e é onde a baixa fricção se ganha ou se perde.

**Independent Test**: num Edital com "Sim", enviar uma inscrição com cada tipo de resposta.

**Acceptance Scenarios**:

1. **Given** um Edital com "Sim", **When** a candidata informa Espírito Santo e "serra", **Then** o sistema
   grava Serra/ES, e a revisão mostra "Serra/ES".
2. **Given** o estado Espírito Santo e o município "Vila Vela", **When** ela avança, **Then** a tela diz que
   não encontrou o município nesse estado, mantém o que foi digitado e leva ao campo.
3. **Given** a resposta "Prefiro não informar" ou "Moro fora do Brasil", **When** ela é escolhida, **Then**
   o município deixa de ser pedido, e a inscrição pode ser enviada.
4. **Given** nenhuma resposta, **When** ela tenta enviar, **Then** o envio é recusado com o encaminhamento
   ao campo.
5. **Given** uma resposta anterior da mesma pessoa, **When** ela abre uma inscrição nova, **Then** a
   resposta vem preenchida, com a origem dita, e pode ser mudada.
6. **Given** um Edital com "Não", **When** a candidata se inscreve, **Then** nada é perguntado nem gravado.
7. **Given** o navegador sem scripts, **When** ela preenche estado e município, **Then** a inscrição segue
   do mesmo jeito.

---

### User Story 3 - Não responder duas vezes (Priority: P1)

A candidata informou Serra/ES na inscrição e foi convocada. No Requerimento de Matrícula, município e
estado já estão preenchidos, e a tela diz de onde vieram. Ela informa o CEP e completa o endereço. Em
outro Edital, que pede o Requerimento já na inscrição, ela informa o endereço só nele: a pergunta do
município não aparece em "Sua inscrição".

**Why this priority**: o usuário pôs essa garantia como condição da aprovação.

**Independent Test**: percorrer a inscrição e o Requerimento nos dois momentos e contar quantas vezes o
município é pedido em branco.

**Acceptance Scenarios**:

1. **Given** um Edital com "Sim" e o Requerimento na convocação, **When** a convocada sem requerimento
   anterior o abre, **Then** município e estado vêm da inscrição, com a origem dita.
2. **Given** um Edital com "Sim" e o Requerimento na inscrição, **When** a candidata se inscreve, **Then**
   "Sua inscrição" não pergunta o município, e o Requerimento diz para que mais ele serve.
3. **Given** um requerimento anterior em Vitória e uma inscrição mais recente em Serra, **When** o
   requerimento novo é aberto, **Then** ele traz Serra/ES e deixa em branco o resto do endereço, que era de
   Vitória.
4. **Given** um requerimento anterior em Serra e uma inscrição mais recente também em Serra, **When** o
   requerimento novo é aberto, **Then** ele traz o endereço anterior completo.
5. **Given** o município preenchido, **When** a pessoa informa um CEP de outro município, **Then** vale o do
   CEP, como hoje.

---

### User Story 4 - Ver de onde vêm os inscritos (Priority: P1)

A gestora abre o Relatório do Edital. A seção "Distribuição geográfica dos inscritos" mostra Serra 320,
Vitória 210, Vila Velha 140, e assim por diante. O Edital tem três cursos. Ela escolhe um deles e vê a
distribuição só daquele curso, ao lado do local da oferta. No PDF que leva à direção estão a tabela geral
e a de cada curso.

**Why this priority**: sem a leitura, o Ifes guardaria um dado pessoal sem uso.

**Independent Test**: num Edital com três Perfis e inscrições em vários municípios, conferir a página, o
filtro e o PDF.

**Acceptance Scenarios**:

1. **Given** um Edital com "Sim" e 800 inscrições enviadas, **When** a gestora abre o relatório, **Then** a
   soma das linhas da distribuição é 800.
2. **Given** três cursos, **When** ela escolhe um, **Then** a soma das linhas é o número de inscrições
   daquele curso, e a página diz qual curso está sendo mostrado.
3. **Given** um município com 4 inscrições no recorte mostrado, **When** a tabela é montada, **Then** ele
   entra em "Outras localidades", sem ser nomeado.
4. **Given** um Edital com um só curso, **When** ela abre o relatório, **Then** não há escolha de curso.
5. **Given** um Edital com "Não", **When** ela abre o relatório, **Then** a seção não existe.
6. **Given** um Edital com "Sim" e o Requerimento na inscrição, **When** ela abre o relatório, **Then** a
   distribuição usa o município do Requerimento.
7. **Given** o filtro aplicado, **When** ela baixa o PDF, **Then** o arquivo traz a tabela geral e a de
   todos os cursos.

---

### User Story 5 - Levar a escolha para o próximo Edital (Priority: P2)

Quem parte de um Edital anterior ou de um Modelo de Edital recebe a mesma escolha, e a confirmação da
cópia a mostra junto do limite de inscrições e do Requerimento.

**Why this priority**: copiar sem avisar faria um Edital pedir dado pessoal sem que ninguém decidisse.

**Independent Test**: reaproveitar um Edital com "Sim" e um com "Não" e conferir a tela e o rascunho.

**Acceptance Scenarios**:

1. **Given** uma origem com "Sim", **When** a cópia é confirmada, **Then** o destino nasce com "Sim", e a
   tela de confirmação disse isso antes.
2. **Given** uma origem publicada antes desta feature, **When** é copiada, **Then** o destino nasce com
   "Não".
3. **Given** um rascunho com "Sim", **When** ele é substituído por uma origem com "Não", **Then** a
   confirmação diz que a escolha atual será descartada.

### Edge Cases

- **A pessoa se muda depois de enviar:** a inscrição guarda o que foi dito no envio. O requerimento aceita
  o endereço novo.
- **Inscrição cancelada e refeita:** a nova traz a resposta anterior para conferência.
- **Duas inscrições em rascunho no mesmo Edital:** a segunda traz a resposta já dada na primeira.
- **Mesmo nome em dois estados** ("Bom Jesus"): o estado decide.
- **Município do Requerimento escrito à mão, sem CEP reconhecido:** se o nome não estiver na lista do
  estado, conta em "Não identificado".
- **Edital com menos de 5 inscrições enviadas:** a seção diz que o detalhe é omitido e por quê.
- **Curso com menos de 5 inscrições:** a tabela dele é omitida, com a mesma frase que o relatório já usa
  para os outros detalhes daquele Perfil.
- **Rascunho antigo e requerimento novo:** a declaração do rascunho vale pela data em que ele foi aberto, e a
  do requerimento, pelo envio. Vence a mais recente.
- **Pessoa inscrita em dois cursos:** conta uma vez em cada um. A tabela conta inscrições, e a nota diz.
- **O momento do Requerimento muda no rascunho do Edital:** a escolha "Sim" ou "Não" não muda. O que muda é
  onde o dado é pedido.
- **Edital que exige residência** (154/2025, 173/2025): a pergunta não confere isso. O caminho continua
  sendo o documento exigido, e a ajuda diz.

---

## Requirements *(mandatory)*

### Composição e publicação

- **FR-10900**: O Edital em elaboração MUST declarar se solicita município e estado de residência do
  candidato. São dois valores, "Não" e "Sim", e o padrão é "Não". Vale para o Edital inteiro (D-001).
- **FR-10901**: A escolha MUST ficar na etapa Inscrição, em seção própria, antes do Requerimento de
  Matrícula, e MUST NOT criar etapa nem página nova.
- **FR-10902**: O sistema MUST NOT oferecer escolha entre obrigatório e facultativo, nem endereço completo
  (D-001).
- **FR-10903**: A gravação MUST exigir a permissão de elaborar o Edital, recusar revisão desatualizada e
  registrar a mudança na trilha. Gravar o mesmo valor MUST NOT gerar registro.
- **FR-10904**: Gravar as outras etapas MUST NOT mudar a escolha.
- **FR-10905**: O conteúdo publicado MUST trazer a escolha sempre, também quando for "Não". Todo conteúdo
  publicado antes desta feature MUST ser lido como "Não", sem alterar o conteúdo gravado, o documento nem o
  resumo dele.
- **FR-10906**: Com "Sim", o Edital em PDF MUST dizer, na seção da inscrição, o que é pedido, a finalidade
  e que a informação não interfere na classificação. Com "Não", MUST NOT mencionar o assunto.
- **FR-10907**: A escolha MUST NOT mudar por Retificação, nem para ligar nem para desligar (D-007).
- **FR-10908**: A Revisão MUST mostrar a escolha, com o caminho para corrigi-la.
- **FR-10909**: Reaproveitar um Edital ou partir de um Modelo de Edital MUST copiar a escolha. A
  confirmação MUST dizer a escolha da origem e, quando houver, a que será descartada no destino.
- **FR-10910**: Os modelos de referência já lançados e o arquivo de importação MUST continuar como estão. Os
  Editais que nascem deles começam com "Não" (D-009).

### Pergunta ao candidato

- **FR-10911**: Com "Sim" e sem Requerimento na inscrição, "Sua inscrição" MUST perguntar o estado e o
  município, em "Seus dados", depois do telefone.
- **FR-10912**: As respostas possíveis MUST ser: um município de um estado; "Moro fora do Brasil"; e
  "Prefiro não informar". Nas duas últimas, o município MUST NOT ser pedido nem gravado.
- **FR-10913**: O município MUST ser conferido no servidor contra a lista oficial de municípios do estado,
  sem distinguir acento, caixa nem espaços repetidos. O sistema MUST gravar o nome oficial, o estado e o
  código do IBGE.
- **FR-10914**: Município não encontrado MUST ser recusado com o que foi digitado mantido na tela e a frase
  que nomeia o estado. O resto da página MUST NOT se perder.
- **FR-10915**: A pergunta MUST funcionar sem script no navegador e sem serviço externo. O sistema MUST NOT
  pedir CEP nela (D-004).
- **FR-10916**: O envio MUST ser recusado quando o Edital pergunta e não há resposta, com o caminho para o
  campo. Guardar o rascunho sem a resposta MUST continuar possível.
- **FR-10917**: A resposta MUST ficar congelada com a inscrição enviada, como os outros dados dela.
- **FR-10918**: Quando o Edital não pergunta, o sistema MUST ignorar qualquer valor recebido e MUST guardar a
  inscrição como "não perguntado", distinto de "Prefiro não informar".

### Uma pergunta só

- **FR-10919**: Com "Sim" e o Requerimento na inscrição, "Sua inscrição" MUST NOT perguntar o município. A
  escolha do Edital MUST continuar disponível (D-002).
- **FR-10920**: Nesse caso, a tela do Requerimento MUST dizer, no grupo do endereço, que o município também
  serve para conhecer a distribuição geográfica dos inscritos.
- **FR-10921**: Uma inscrição nova que pergunta o município MUST nascer com a declaração mais recente da
  mesma pessoa, vinda de outra inscrição ou de um requerimento enviado, com a origem dita e editável. Sem
  declaração, ou com município de requerimento fora da lista, MUST nascer em branco (D-003).
- **FR-10922**: Um requerimento novo MUST nascer com o município e o estado informados em inscrição da mesma
  pessoa quando essa declaração for mais recente que o último requerimento enviado, ou quando não houver
  nenhum (D-003).
- **FR-10923**: Se esse município for o do requerimento anterior, o endereço anterior MUST vir
  completo. Se for outro, CEP, logradouro, número, complemento e bairro MUST ficar em branco.
- **FR-10924**: "Moro fora do Brasil" e "Prefiro não informar" MUST NOT alterar o preenchimento do
  requerimento.
- **FR-10925**: O preenchimento inicial MUST NOT mudar o que o Requerimento exige, o efeito do CEP nem um
  rascunho de requerimento já existente.

### Leitura

- **FR-10926**: O Relatório do Edital com "Sim" MUST ter a seção "Distribuição geográfica dos inscritos",
  com município e estado, número de inscrições enviadas e percentual, da maior para a menor, em empate por
  nome. Inscrição cancelada MUST NOT contar, como no resto do relatório. Com "Não", a seção MUST NOT existir.
- **FR-10927**: As linhas MUST somar o número de inscrições enviadas do recorte. "Fora do Brasil", "Prefere
  não informar" e "Não identificado" MUST ser linhas próprias, com as duas últimas depois das localidades.
- **FR-10928**: Havendo mais de um curso ou oferta, a página MUST permitir escolher um deles e mostrar só a
  distribuição dele, com o nome e, quando declarado, o local da oferta. A escolha MUST funcionar sem script,
  ter endereço próprio e MUST NOT mudar o resto do relatório (D-005).
- **FR-10929**: O PDF MUST trazer a tabela geral e, havendo mais de um curso ou oferta, a distribuição de
  todos eles, qualquer que seja o filtro da página. Cada tabela do PDF MAY nomear só as 10 maiores
  localidades, somando as demais em "Outras localidades" e dizendo isso na nota.
- **FR-10930**: Com o Requerimento na inscrição, a distribuição MUST usar o município do requerimento enviado
  com a inscrição, conferido contra a mesma lista. O que não for encontrado MUST contar em "Não
  identificado".
- **FR-10931**: Em cada tabela, localidade com menos de 5 inscrições MUST ser somada em "Outras localidades",
  sem nome. Edital com menos de 5 inscrições, e Perfil cujos detalhes o relatório já omite, MUST NOT ter a
  tabela, com a frase do motivo (D-006).
- **FR-10932**: A seção MUST dizer que o dado é informado pelo candidato, não é conferido, conta inscrições
  e não diz como a pessoa soube do Edital.
- **FR-10933**: A leitura MUST exigir a mesma autorização do Relatório do Edital.

### Proteção do dado

- **FR-10934**: A resposta MUST aparecer ao próprio candidato e, no detalhe da inscrição, a quem já pode
  consultar inscrições. MUST NOT aparecer em lista pública, comprovante, avaliação, classificação, sorteio,
  convocação nem no texto da trilha.
- **FR-10935**: A resposta MUST NOT entrar em nenhuma regra de elegibilidade, pontuação, desempate, reserva
  de vaga ou convocação.
- **FR-10936**: O ponto da coleta MUST informar a finalidade antes da resposta. O sistema MUST NOT usar a
  resposta para mensagens nem oferecer exportação nominal por município (D-008).

### Experiência

- **UX-2600**: A pergunta MUST acrescentar no máximo dois campos à página da inscrição, sem página nem passo
  novo, e MUST caber em 375 px sem rolagem horizontal.
- **UX-2601**: Os textos MUST ser curtos e em palavras do candidato: "Em qual estado você reside?" e "Em qual
  município?". O estado aparece pelo nome por extenso.
- **UX-2602**: Estado, município, recusa e origem do preenchimento MUST ser lidos por leitor de tela, e a
  recusa MUST receber o foco, como nas outras recusas da página.
- **UX-2603**: Na composição, a seção MUST ter uma pergunta, duas respostas e uma linha de ajuda. O resto vai
  para "Como preencher".
- **UX-2604**: Na distribuição, a informação MUST estar em texto na tabela. Barra ou gráfico, se houver, é
  complemento.

### Key Entities

- **Escolha do Edital**: se solicita município e estado. É da raiz do Edital e do conteúdo publicado.
- **Resposta de residência**: da inscrição. Tem a espécie (não perguntado, município, fora do Brasil,
  prefere não informar) e, no município, o nome oficial, o estado e o código do IBGE.
- **Lista de municípios**: referência oficial do IBGE, distribuída com o sistema.

---

## Decisões

### D-001 — Duas respostas, sem grau de obrigatoriedade

O Edital responde "Não" ou "Sim". Um terceiro nível, o endereço completo, falha no critério da necessidade:
rua e número não respondem a nenhuma pergunta de planejamento que o município não responda. Obrigatório ou
facultativo por Edital produziria dados que não se comparam, e um campo em branco não diria se a pessoa
recusou ou não viu. "Prefiro não informar" diz.

### D-002 — Com o Requerimento na inscrição, a escolha continua disponível

**Revê o parecer**, que deixava a escolha indisponível nesse caso. Indisponível, ela obrigaria o sistema a
montar a distribuição sem que ninguém tivesse decidido, ou a não montar. Disponível, "Sim" quer dizer sempre
a mesma coisa: este Edital quer conhecer a distribuição. O que muda é só de onde vem o dado. Também some uma
recusa entre dois campos, e nenhum Edital antigo passa a ter o endereço usado para outra finalidade.

### D-003 — Vale a declaração mais recente da própria pessoa

O parecer deixava o requerimento anterior sempre vencer. Isso faria quem disse "Serra" na inscrição
reencontrar "Vitória" no requerimento e corrigir o que já tinha respondido. Quando os municípios divergem, o
resto do endereço antigo sai, porque rua e CEP são de outra cidade.

### D-004 — Lista oficial de municípios, sem CEP

O CEP é mais preciso que o necessário, e a base local dele pode estar vazia. A lista do IBGE tem 5.571
nomes, nenhum repetido no mesmo estado, e não depende de serviço externo.

### D-005 — Curso ou oferta é o Perfil

O GPS não tem entidade "curso". O Perfil é a unidade de oferta, e nos Editais reais ele é um curso, um polo
ou uma função. A tela diz "curso ou oferta" e mostra o nome do Perfil. Somar Perfis do mesmo curso em polos
diferentes exigiria um dado que não existe, e fica fora.

### D-006 — A privacidade segue a regra do relatório, sem supressão entre tabelas

Localidade com menos de 5 não é nomeada, e o Perfil que o relatório já omite (`100`, FR-2587) também não tem
a tabela. Comparando a tabela geral com as dos cursos, ainda se pode deduzir que um curso tem, por exemplo,
3 inscritos de Serra. É um número sem nome nem situação, e impedir isso esconderia o maior município de um
curso por causa de 3 inscrições em outro. O caso que revelaria a residência de alguém, o do curso muito
pequeno, já está coberto pela omissão do Perfil. **A confirmar com o encarregado de dados.**

### D-007 — Não se retifica

Mudar no meio do prazo deixaria parte dos inscritos com a pergunta e parte sem. É a mesma razão do momento do
Requerimento (`029`).

### D-008 — A finalidade é conhecer a procura, e campanha é outra coisa

A resposta serve para leitura somada e para poupar digitação à própria pessoa. Usar dados de candidatos em
divulgação pede consentimento próprio e específico, em outra spec. Uma integração futura com o Ifes ADS
receberia totais, e não pessoas.

### D-009 — A importação fica como está

O arquivo de importação também não traz o Requerimento de Matrícula. Acrescentar a escolha depois, como campo
opcional, não quebra arquivos existentes.

---

## Fora do escopo

Endereço completo na inscrição; campanhas, CRM e integração com o Ifes ADS; canal por onde a pessoa soube do
Edital; mapa; comparação entre Editais e entrada no Relatório consolidado; padronização do local da oferta;
comprovação de residência; exportação nominal.

---

## Success Criteria *(mandatory)*

- **SC-4700**: Num Edital com "Sim", quem nunca respondeu informa estado e município com no máximo dois campos
  a mais. Quem já respondeu não digita nada.
- **SC-4701**: Em nenhum percurso o município é pedido em branco a quem já o informou: inscrição e depois
  requerimento, requerimento e depois inscrição, e duas inscrições seguidas.
- **SC-4702**: Num Edital com "Não", a página da inscrição, o PDF e o relatório são iguais aos de antes.
- **SC-4703**: A soma da distribuição é igual ao número de inscrições enviadas, no Edital e em cada curso.
- **SC-4704**: Nenhuma tabela nomeia localidade com menos de 5 inscrições.
- **SC-4705**: O conteúdo e o resumo de todo Edital publicado antes continuam idênticos.
- **SC-4706**: A 375 px, a página da inscrição cresce no máximo 400 px, sem rolagem horizontal.
- **SC-4707**: Em teste com ao menos 5 pessoas do público, todas respondem sem ajuda e sabem dizer que a
  resposta não muda a classificação. *Validação humana, depois da implementação.*

---

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Quem elabora ganha uma escolha com padrão "Não", e a leitura é
   opcional.
2. **Gera pendência para Minhas atividades?** Não. Nenhum ato fica à espera de alguém.
3. **Altera um fluxo existente?** Sim, em dois pontos: a etapa Inscrição ganha uma pergunta, e o Relatório do
   Edital ganha uma seção quando o Edital solicita o dado.
4. **Muda tutorial ou ajuda contextual?** Sim. "Como preencher", na etapa Inscrição, ganha o texto da nova
   seção. Os tutoriais do Guia do GPS que citam a etapa são conferidos na entrega.
5. **Pede procedimento novo?** Sim, um fora do GPS: levar o texto da finalidade e a base legal ao encarregado
   de dados antes do primeiro Edital real com "Sim". Fica registrado no quickstart e no parecer.

---

## Assumptions

- "Curso" e "oferta" são o Perfil do Edital (D-005).
- A lista de municípios muda raramente, e atualizá-la é manutenção do sistema. Inscrições enviadas mantêm o
  nome e o código do envio.
- A versão do conteúdo publicado é a próxima livre quando esta feature entrar. A `204` reserva a 30 e ainda
  não foi implementada.
- A base legal sugerida é a da política pública e dos estudos (LGPD, art. 7º, III e IV), e cabe ao
  encarregado confirmá-la.
