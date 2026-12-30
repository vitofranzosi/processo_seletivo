# Feature Specification: Exportar e importar Editais entre instalações

**Feature Branch**: `claude/253-exportacao-e-importacao-de-editais`

**Created**: 2026-12-30

**Status**: aprovada pelo usuário em 30/12/2026, com sete decisões e três acréscimos; implementada em 30/12/2026

**Input**: "Li o estudo de viabilidade e aprovei a direção arquitetural proposta, especialmente a alternativa D, com reaproveitamento do conteúdo canônico versionado, do mecanismo de cópia existente e da experiência de importação e revisão já disponível no GPS."

**Evidência**: [estudo de viabilidade](../../doc/estudo-exportacao-importacao-de-editais-2026-12-30.md), com prova de conceito entre dois bancos e [protótipo](../../doc/estudo-exportacao-importacao-de-editais-2026-12-30/prototipo/index.html)

> **Faixa de identificadores.** Abre em FR-15700, SC-8650 e UX-4550. Entre todas as branches e worktrees de 30/12, os maiores números em uso eram 15642, 8606 e 4502, os três da `252`.

## Por que esta feature existe

A comissão compõe e ensaia um processo seletivo na instalação de homologação. Quando termina, refaz tudo à mão na de produção. Nada garante que o que foi publicado é o que foi ensaiado, e a parte que mais se ajusta num ensaio — corte, reversão de vaga, efeito de cada Etapa — é a que erra em silêncio.

O GPS já sabe copiar a configuração de um Edital para o rascunho de outro, com identidades novas: é o que o reaproveitamento (`023`), o modelo da instituição (`188`) e o modelo do GPS (`201`) fazem, pela mesma rotina. Falta a origem que atravessa de uma instalação para outra: um arquivo.

O estudo provou a viabilidade entre dois bancos, com duas Unidades e duas autoridades: nenhuma diferença inesperada entre o que a origem publicou e o que o destino publicou, e o mesmo resultado, pessoa a pessoa, na seleção por pontuação.

## O que o usuário decidiu em 30/12/2026

| Pergunta | Decisão |
|---|---|
| De que situações se exporta | Publicado e encerrado. O rascunho fica para depois |
| Com Retificação, qual versão vai | A vigente no momento da exportação |
| Anexos | Vão inteiros no arquivo |
| Contato e extração do sorteio da origem | Não se aplicam no destino |
| Conteúdo do arquivo | Fiel ao publicado, com a tela dizendo o que ele contém |
| Quem exporta e importa | Quem tem `edital:elaborar`, no escopo |
| Quando | Agora, sem prender o primeiro Edital em produção a esta entrega |
| Rascunho com conteúdo | A importação não sobrescreve: só entra em rascunho vazio |

Três acréscimos sobre o estudo: **avisar as diferenças entre as instalações** entra na primeira entrega; **dizer o que precisará ser refeito depois de publicar**, sem transportar nada disso; e **mostrar o que mudou desde a importação**, se couber sem armazenamento significativo — coube (D-006).

Uma correção: a tela de exportar do protótipo dizia que o contato e a extração do sorteio não estavam no arquivo. Estão, porque o arquivo é fiel; o que não acontece é serem aplicados. As telas separam **o que o arquivo contém**, **o que será aplicado** e **o que se configura de novo**.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Levar o Edital ensaiado para produção (Priority: P1)

Marina ensaiou o Edital 14/2027 em homologação. Abre a página dele, escolhe "Exportar a configuração", lê o que vai e baixa o arquivo. Em produção, o Gestor cria o Edital 3/2027. Marina abre a composição, escolhe "Partir de um arquivo", envia o arquivo e vê a conferência: o que entra, o que não se aplica e o que ainda faltará compor. Confirma. O rascunho recebe os Perfis, o quadro de vagas, o Cronograma, as Etapas, a Classificação, os documentos, o texto e os anexos.

**Why this priority**: é o objetivo da feature.

**Independent Test**: exportar um Edital publicado e retificado, importar em Edital vazio de outra Unidade, publicar e comparar os dois conteúdos.

**Acceptance Scenarios**:

1. **Given** um Edital publicado com uma Retificação em vigor, **When** Marina exporta, **Then** o arquivo leva as vagas e as datas da versão que vigora, e não as do dia da publicação.
2. **Given** o arquivo e um Edital vazio em elaboração, **When** Marina confere e confirma, **Then** o rascunho recebe a configuração com identidades novas, e número, título, descrição e contato continuam os do destino.
3. **Given** o Edital importado de um certame por sorteio, **When** Marina abre a Revisão, **Then** o GPS cobra a extração do sorteio deste certame.
4. **Given** o Edital importado e publicado, **When** se compara com o da origem, **Then** tudo é igual, salvo identificação, contato, extração do sorteio e situação dos Eventos.

### User Story 2 — Saber em que a outra instalação é diferente (Priority: P1)

A comissão ensaiou a renúncia à vaga em homologação. Em produção, a renúncia está desligada. Ao conferir o arquivo, Marina vê uma tabela: o recurso, como estava na origem e como está aqui, e o que isso pede dela. A fonte de demonstração do sorteio, que o Edital ensaiado usa, aparece como algo que impede a submissão até ser trocada.

**Why this priority**: sem isto a função promete mais do que entrega. A configuração chega igual, e o comportamento não.

**Independent Test**: importar, numa instalação com a renúncia desligada, um arquivo exportado de uma instalação com ela ligada.

**Acceptance Scenarios**:

1. **Given** um arquivo de instalação com a renúncia ligada e o destino com ela desligada, **When** Marina confere, **Then** a diferença aparece como algo a revisar, com as duas situações lado a lado.
2. **Given** um Edital que sorteia por uma fonte que o destino não tem, **When** Marina confere, **Then** a conferência pede a fonte do sorteio deste Edital, entre as que a instalação oferece, e só importa com ela escolhida.
3. **Given** um Edital sem Etapa que admita vídeo, **When** as instalações diferem na verificação por vídeo, **Then** a diferença não aparece.
4. **Given** qualquer diferença, **When** a importação termina, **Then** nenhuma configuração da instalação de destino mudou.

### User Story 3 — Saber o que refazer depois de publicar (Priority: P2)

O Edital de origem tinha agenda na Etapa de Prova Didática, orientação de atendimento da convocação e texto para depois da vaga confirmada. Nada disso viaja. A conferência diz a Marina o que existia lá e precisará ser feito aqui depois de publicar, pelo nome da Etapa e do Perfil. A lista continua visível na composição e na página do Edital publicado.

**Why this priority**: reduz o esquecimento operacional sem transportar pessoas, datas nem links.

**Independent Test**: exportar um Edital com agenda numa Etapa e conferir a relação no destino.

**Acceptance Scenarios**:

1. **Given** um Edital de origem com agenda numa Etapa, **When** Marina confere o arquivo, **Then** a relação nomeia a agenda daquela Etapa.
2. **Given** um Edital de origem sem nenhuma dessas configurações, **When** Marina confere, **Then** a relação traz só o que sempre se faz no destino.
3. **Given** a relação, **When** se inspeciona o arquivo, **Then** não há nela nome de pessoa, data, link nem texto operacional.

### User Story 4 — Ver o que mudou desde a importação (Priority: P2)

Depois de importar, Marina reprograma o Cronograma e, sem perceber, troca um critério de desempate. Na Revisão, o GPS mostra, parte por parte, o que continua como foi importado e o que mudou: "Cronograma — 18 datas alteradas", "Classificação — 1 item alterado".

**Why this priority**: fecha a lacuna entre o ensaio e o que se submete.

**Independent Test**: importar, alterar uma data e um critério, e ler a Revisão.

**Acceptance Scenarios**:

1. **Given** um rascunho importado e não alterado, **When** Marina abre a Revisão, **Then** todas as partes aparecem como preservadas.
2. **Given** um rascunho com o Cronograma reprogramado, **When** Marina abre a Revisão, **Then** o Cronograma diz quantos Eventos mudaram, e as demais partes continuam preservadas.
3. **Given** o contato do destino e a extração declarada no destino, **When** Marina abre a Revisão, **Then** nenhum dos dois conta como alteração.

### User Story 5 — O arquivo que não pode entrar (Priority: P1)

A homologação foi atualizada antes da produção. Marina envia um arquivo exportado pela versão nova. O GPS recusa antes de gravar, diz por quê e o que fazer. O mesmo vale para o arquivo alterado, o que não é do GPS e o que passa dos limites.

**Why this priority**: importar parte de um Edital sem avisar é pior do que não importar.

**Independent Test**: enviar cada arquivo ruim e conferir que nada foi gravado.

**Acceptance Scenarios**:

1. **Given** um arquivo de versão mais nova do GPS, **When** Marina confere, **Then** a recusa diz que esta instalação precisa ser atualizada, e nada é gravado.
2. **Given** um arquivo com uma vaga alterada à mão, **When** Marina confere, **Then** a recusa diz que o arquivo foi alterado depois de exportado.
3. **Given** um arquivo conferido e outro enviado na confirmação, **When** Marina confirma, **Then** nada é gravado e o GPS confere o que chegou.

### Edge Cases

- **Retificação publicada com vigência futura.** Não entra no arquivo. A tela de exportar a nomeia, com a data em que passa a valer.
- **Ensaio conduzido até o fim.** As datas do arquivo já passaram. A conferência o diz, e a saída é a reprogramação do Cronograma (`244`).
- **Arquivo de outra Unidade.** Importa. O cabeçalho, a autoridade e o canal de atendimento são os do destino; a conferência avisa.
- **Arquivo exportado antes de existirem os indicadores da instalação.** A conferência diz que não pôde comparar, e não que não há diferença.
- **Rascunho que recebe conteúdo entre a conferência e a confirmação.** Conflito explicado, como na `183`.
- **Navegador sem script.** A conferência pede o mesmo arquivo de novo para importar.
- **Edital ensaiado com a fonte de demonstração do sorteio.** A instalação de produção não a oferece, e o rascunho recusa fonte que a instalação não consulta. A fonte deste Edital é escolhida na conferência (FR-15745).
- **Anexo que não é PDF, arquivo com item a mais, caminho forjado, tamanho declarado menor que o real.** Recusa na leitura.
- **Edital cancelado, em elaboração, em revisão ou homologado.** Não exporta: a rota responde como inexistente.

## Requirements *(mandatory)*

### Exportar

- **FR-15700**: O GPS MUST oferecer "Exportar a configuração" na página do Edital publicado ou encerrado, a quem tem `edital:elaborar` no escopo do Edital. Nas demais situações e para os demais, a rota MUST responder como inexistente.
- **FR-15701**: O arquivo MUST levar a configuração que vigora no instante da exportação. Retificação publicada com vigência futura MUST NOT entrar, e a tela MUST nomeá-la com a data em que passa a valer.
- **FR-15702**: O arquivo MUST levar o conteúdo como a origem o publicou, sem retirar nada, os bytes de cada anexo e a descrição da origem: Edital, situação, Unidade, instante e se a instalação é de produção. MUST NOT levar nome de pessoa da equipe.
- **FR-15703**: A tela de exportar MUST separar três coisas: o que o arquivo contém; o que está no arquivo e não será aplicado no destino (identificação, contato, extração do sorteio, situação dos Eventos); e o que não está no arquivo (execução, equipe, cadastro da instalação, configurações feitas depois de publicar).
- **FR-15704**: O arquivo MUST declarar os recursos da instalação de origem que mudam o comportamento de um Edital, em lista fechada (`contracts/arquivo.md`), e as fontes de sorteio que ela oferece. MUST NOT levar endereço, credencial, segredo nem configuração de infraestrutura.
- **FR-15705**: O arquivo MUST declarar quais configurações feitas depois da publicação existiam na origem — agenda por Etapa, orientação de atendimento, texto para depois da vaga confirmada, sequência de convocação transcrita e documentos da formalização —, só pela existência e pelo nome da Etapa ou do Perfil. MUST NOT levar pessoa, data, link nem texto dessas configurações.
- **FR-15706**: Exportar MUST registrar na trilha do Edital quem exportou, quando e os identificadores de integridade do conteúdo e do arquivo. O arquivo MUST NOT ser guardado.
- **FR-15707**: Exportar MUST NOT alterar o Edital: nem a situação, nem a revisão, nem as versões.
- **FR-15708**: O identificador de integridade do conteúdo exportado MUST ser o da versão publicada que vigora.
- **FR-15709**: O Edital cujo arquivo passaria dos limites que a importação aceita MUST NOT ser exportado, e a tela MUST dizer qual limite.

### O arquivo e a leitura

- **FR-15710**: O arquivo recebido MUST ser tratado como entrada não confiável e conferido nesta ordem, antes de qualquer gravação: tamanho do arquivo; estrutura, com lista fechada de itens; tamanho declarado e tamanho real de cada item; quantidade de anexos; total descomprimido; legibilidade; tipo do arquivo; integridade do conteúdo e de cada anexo; anexos em PDF; e correspondência entre os anexos citados e os presentes.
- **FR-15711**: O arquivo exportado por versão do GPS mais nova que a da instalação MUST ser recusado na leitura, com a orientação de atualizar a instalação.
- **FR-15712**: O arquivo de versão anterior compatível MUST ser convertido como o GPS converte um Edital publicado naquela versão, e a conferência MUST dizer que houve conversão.
- **FR-15713**: A conferência MUST apresentar a origem como declarada no arquivo. MUST NOT afirmar procedência a partir da integridade.
- **FR-15714**: Toda recusa MUST dizer o motivo na língua de quem compõe e MUST NOT gravar nada.

### Importar

- **FR-15720**: A porta "Partir de um arquivo" MUST aceitar o arquivo de Edital exportado e o arquivo de configuração da `183`, reconhecendo o tipo pelo conteúdo. O caminho da `183` MUST continuar como é.
- **FR-15721**: A importação MUST exigir Edital em elaboração, rascunho vazio, `edital:elaborar` no escopo do destino e Processo que aceita mudança. Rascunho com conteúdo MUST ser recusado, sem oferta de substituição.
- **FR-15722**: Antes de gravar, o GPS MUST conferir executando a importação inteira e desfazendo-a, e mostrar: o que entra; o que não se aplica; o que não vem no arquivo; o que ainda faltará compor, com o que impede a submissão; as diferenças entre as instalações; e o que se refaz depois de publicar.
- **FR-15723**: A confirmação MUST gravar só se o arquivo recebido for o conferido, para o mesmo Edital, a mesma revisão, a mesma pessoa e o mesmo escopo, dentro da validade da conferência. Caso contrário MUST conferir de novo o que chegou e avisar.
- **FR-15724**: A gravação MUST usar a rotina de cópia das demais origens: identidades novas, referências trocadas, e sem aplicar identificação, contato, extração do sorteio, situação dos Eventos e regra de CPF coincidente da origem. Cada anexo MUST nascer como arquivo próprio do rascunho, com os bytes do arquivo importado.
- **FR-15725**: A importação MUST ser uma transação, e a repetição do mesmo pedido MUST terminar onde o primeiro terminou.
- **FR-15726**: A importação MUST NOT criar Processo, Edital, pessoa, Unidade ou autoridade, nem submeter, homologar, publicar ou notificar.
- **FR-15727**: A importação MUST registrar na trilha do destino: os identificadores de integridade, o nome do arquivo, a origem declarada, a versão do arquivo e a aplicada, os itens a revisar, as diferenças entre as instalações, o que se refaz depois de publicar e o retrato para a comparação da FR-15760.
- **FR-15728**: A conferência MUST perguntar se as datas se mantêm ou se reprogramam, dizendo a primeira e a última e se as inscrições do arquivo já terminaram. "Manter" MUST vir marcado.
- **FR-15729**: A Unidade, o cabeçalho, a autoridade e o canal de atendimento MUST ser os do destino. O arquivo de outra Unidade MUST importar, com aviso.

### As diferenças entre as instalações

- **FR-15740**: A conferência MUST comparar os recursos que o arquivo declara com os da instalação de destino e mostrar só as diferenças que alcançam o Edital do arquivo.
- **FR-15741**: Cada diferença MUST ter um nível, dito em palavras: informa; pede revisão; impede a submissão ou a publicação; pede uma escolha para importar (FR-15745); impede a importação (FR-15711).
- **FR-15742**: Os recursos comparados, o nível de cada um e a regra que diz se alcança o Edital MUST ser os de `contracts/arquivo.md`.
- **FR-15743**: A importação MUST NOT alterar configuração da instalação de destino, e a tela MUST dizê-lo.
- **FR-15744**: Sem os indicadores no arquivo, a conferência MUST dizer que a comparação não pôde ser feita.
- **FR-15745**: Quando o Edital do arquivo sorteia por fonte que a instalação de destino não oferece, a conferência MUST pedir a fonte do sorteio deste Edital, entre as que a instalação oferece, e a importação MUST gravar a escolhida no lugar da ausente, registrando a troca. Sem a escolha, MUST NOT importar. O resto do método do sorteio MUST entrar como está no arquivo.

### O que se refaz depois de publicar

- **FR-15750**: A conferência MUST listar as configurações que existiam na origem e se refazem no destino depois de publicar, pelo nome da Etapa ou do Perfil.
- **FR-15751**: A lista MUST continuar disponível, lida do registro da importação: na composição, até a publicação, e na página do Edital, depois dela.
- **FR-15752**: A lista MUST NOT criar pendência, tarefa nem impedimento.

### O que mudou desde a importação

- **FR-15760**: Na Revisão do rascunho importado, o GPS MUST mostrar, para cada parte da configuração, se ela está como foi importada ou quantos itens mudaram, saíram ou entraram.
- **FR-15761**: A comparação MUST ser com o rascunho como ficou ao fim da importação. O que a importação não aplica MUST NOT contar como alteração.
- **FR-15762**: O registro MUST guardar só um identificador de comparação por item, e MUST NOT guardar o conteúdo importado.
- **FR-15763**: A comparação MUST NOT impedir a submissão.

### A composição

- **FR-15770**: O rascunho importado MUST mostrar, em toda etapa da composição até a publicação, de que arquivo partiu e os itens a revisar por categoria, lidos do registro da importação.
- **FR-15771**: A tela de exportar MUST avisar que os textos e os anexos vão como foram publicados, com o que neles houver.

### As telas

- **UX-4550**: A entrada "Exportar a configuração" fica no cartão "Ações e consultas do Edital", entre as consultas, e não entre os atos do certame.
- **UX-4551**: A tela de exportar não pede escolha nenhuma: uma página, três listas e um botão.
- **UX-4552**: A porta "Partir de um arquivo" diz os dois tipos de arquivo que aceita.
- **UX-4553**: A conferência abre com a situação em uma de quatro formas: pronto para importar; pode importar, com pontos a resolver; falta escolher a fonte do sorteio; não pode ser importado.
- **UX-4554**: A ficha do arquivo diz o tipo, de onde ele declara vir, o Edital de origem e o de destino.
- **UX-4555**: As diferenças entre as instalações vêm em tabela, com a origem e esta instalação lado a lado e o nível em palavras.
- **UX-4556**: O que se refaz depois de publicar vem em lista própria, separada do que impede a submissão.
- **UX-4557**: Conferir e importar acontecem na mesma página, com o arquivo ainda escolhido. Sem script, a página pede o mesmo arquivo de novo.
- **UX-4558**: Nenhuma tela usa "esquema", "hash", "manifesto" ou "conteúdo canônico".
- **UX-4559**: O que mudou desde a importação vem em lista, com a situação de cada parte em palavras, e não em cor.

### Key Entities

- **Arquivo de Edital exportado**: a configuração vigente de um Edital, os anexos e a descrição da origem. Não é guardado em instalação nenhuma.
- **Registro de exportação** e **registro de importação**: eventos da trilha. O segundo é a memória de onde o rascunho partiu, do que revisar, das diferenças entre as instalações, do que se refaz e do retrato para comparação.

## Success Criteria *(mandatory)*

- **SC-8650**: Em cada um dos seis modelos do GPS, o Edital exportado e importado publica uma configuração igual à da origem, salvo o que as regras mandam não levar, e nenhuma identidade da origem chega ao destino.
- **SC-8651**: O certame conduzido nos dois Editais, com as mesmas pessoas e decisões, dá o mesmo resultado pessoa a pessoa na seleção por pontuação, e as mesmas quantidades no sorteio.
- **SC-8652**: Um arquivo com dez anexos e mais de 20 MB é conferido e importado pela interface.
- **SC-8653**: Nenhuma recusa grava linha, evento ou avanço de revisão.
- **SC-8654**: Quem não usa a função encontra o GPS de antes: as suítes do reaproveitamento, da biblioteca, dos modelos do GPS e da importação da `183` passam sem alteração.
- **SC-8655**: O documento que o destino publica tem o mesmo texto do documento da origem, descontados cabeçalho, identificação, contato, extração do sorteio e assinatura.
- **SC-8656**: Uma pessoa da equipe exporta em homologação e importa em produção sem ajuda. *(humano, pendente)*
- **SC-8657**: O arquivo não traz identificador de pessoa nem de inscrição: o que ele tem além do conteúdo publicado são indicadores e nomes de Etapa e de Perfil.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. Exportar e importar são opcionais; quem compõe direto em produção continua como hoje.
2. **Gera pendência para Minhas atividades?** Não. A lista do que se refaz depois de publicar é informativa e não entra na derivação (FR-15752).
3. **Altera um fluxo existente?** Sim. A porta "Partir de um arquivo" passa a aceitar dois tipos, e a página do Edital publicado ganha um botão. Quem envia o arquivo da `183` não nota diferença.
4. **Muda tutorial ou ajuda contextual?** Sim. A frase da porta "Partir de um arquivo" e a página "Arquivo de configuração", que passa a dizer que existe o outro tipo.
5. **Pede procedimento novo?** Sim. Atualizar a produção antes de importar arquivo de homologação mais nova; guardar o arquivo entre o ensaio e a publicação. Fica no manual de implantação e nas Novidades.

## Assumptions

- A homologação e a produção são instalações separadas do mesmo GPS, e a produção nunca recebe cópia de banco (`doc/implantacao-em-producao-ubuntu.md`, §10.3).
- O limite de 32 MiB cabe no que o proxy da gestão já aceita (60 MB) e em anexos de até 5 MiB cada.
- A resposta à decisão 4 vale para todo certame: a extração reutilizada é recusada pelo próprio GPS, como a prova de conceito mostrou.

## O que muda em outras specs

| Onde | O quê |
|---|---|
| `023`, FR-011 | A rotina que cria os anexos do destino passa a receber de onde vêm os bytes. Para as três origens que existiam, vêm de onde vinham |
| `183`, UX-1051 | A tela "Partir de um arquivo de configuração" passa a se chamar "Partir de um arquivo" e a aceitar os dois tipos. O contrato, a leitura e a conferência da `183` não mudam |
| `188` e `201`, fora de escopo | A exportação e a portabilidade entre instalações deixam de estar fora. A biblioteca não muda de finalidade: o arquivo não vira modelo |

## O que fica de fora

- **Exportar rascunho, Edital em revisão, homologado ou cancelado.** O rascunho pede tratar as confirmações dos modelos de etapa (`199`), que moram fora do conteúdo.
- **Transportar o que se configura depois de publicar**: agenda, equipe, orientações, textos, formalização. Só a existência é declarada.
- **Arquivo como modelo da biblioteca**, e biblioteca entre instituições.
- **Substituir um rascunho com conteúdo.**
- **Assinatura que prove a procedência do arquivo.**
- **Dizer o que mudou item a item**, com o valor de antes e o de agora. A comparação diz quantos, por parte.
