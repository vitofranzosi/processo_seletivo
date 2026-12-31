# Feature Specification: A retenção das perguntas e a página "Dúvidas dos visitantes"

**Feature Branch**: `claude/258-retencao-das-perguntas` e `claude/258-duvidas-dos-visitantes`, um PR cada, empilhados sobre os da `257`

**Created**: 2026-12-30

**Status**: aprovada pelo usuário em 30/12/2026, a partir de `doc/proposta-duvidas-dos-visitantes-2026-12-30.md` e do protótipo dela.

**Input**: a comissão quer saber, durante a seleção, o que os candidatos perguntam e não conseguem resolver. A instituição quer guardar os números por muito tempo, e o
texto das perguntas por pouco.

> Faixa: FR-16200 a FR-16232, SC-9200 a SC-9206, UX-4900 a UX-4906. Tetos medidos em todas as worktrees em 30/12/2026: 16114, 9104 e 4804.

## As decisões do usuário (30/12/2026)

1. A interação da página pública se apaga depois do prazo, e vira contagem mensal por Edital. A limpeza diária que já existe faz isso.
2. **90 dias é a proposta ao encarregado de dados, e não prazo aprovado.**
3. Lê quem gere a comissão daquele Processo (`pode_gerir_comissao`): o Gestor da unidade e a presidência ativa. O Administrador institucional, o publicador e quem só avalia não
   leem por serem isso. Nenhum papel e nenhuma permissão nova.
4. A página fica disponível desde o primeiro Edital, com uma lista só e filtros simples.
   *Complementado no mesmo dia:* são quatro, e o último traz **todas as perguntas** ainda guardadas, porque conhecer o universo delas era parte do pedido original. O resumo ganha dois
   percentuais, sempre com os números absolutos.
5. O candidato lê "Não encontrei essa informação no Edital.", e a orientação de não informar dados pessoais.

## Fora do escopo

- a abertura pública em produção e os requisitos dela que dependem da instituição (`RA-3`, entre outros);
- exportação, painel institucional, gráfico, assunto por IA, integração com e-mail, protótipo novo;
- as cópias de segurança e o registro do serviço de IA: o GPS não os apaga, e a spec declara isso.

## User Scenarios

### US1 — O texto sai, e os números ficam (P1)

1. **Given** interações da página pública além do prazo, **When** a limpeza diária roda, **Then** elas deixam de existir e as contagens do Edital são as mesmas de antes.
2. **Given** a limpeza que roda duas vezes, duas ao mesmo tempo, ou que cai no meio, **Then** nada se conta em dobro e nada se perde.
3. **Given** uma conversa que atravessa o corte, **Then** ela conta uma vez, e cada pergunta sai no próprio prazo.
4. **Given** alguém que volta à conversa depois de as perguntas dela saírem, **Then** começa outra conversa, com outra chave.

### US2 — Ver o que os visitantes não resolveram (P1)

1. **Given** um Edital com perguntas, **When** a presidência abre a página, **Then** vê o resumo, as perguntas que merecem atenção, os tipos de resposta e as partes mais citadas.
2. **Given** uma pergunta sem informação encontrada **e** com avaliação negativa, **Then** ela aparece uma vez em "Merecem atenção" e nos dois filtros.
3. **Given** uma resposta com trecho citado que não esclareceu, **When** a abre, **Then** lê a resposta e os trechos.
4. **Given** só contagens, sem pergunta guardada, **Then** a página diz que o texto já saiu e mostra os números.
5. **Given** quem só avalia, publica ou administra a instituição, **Then** a página recusa e o Edital não oferece o link.

### Edge Cases

- **Edital sem nenhuma pergunta**: a página diz isso, sem tabelas de zeros.
- **Perguntas guardadas, e nenhuma merece atenção**: diz que não há, e os números continuam.
- **Assistente encerrado no Edital**: a página continua, com o que foi perguntado.
- **Pergunta vazia, recusada ou com falha**: conta entre as sem resposta, e só aparece em "Todas as perguntas". A recusada por tamanho aparece cortada.
- **Resposta barrada pela conferência**: ninguém a leu, e o texto dela não aparece.
- **Limite de tempo da rotina perdido por dias**: a próxima execução alcança tudo o que venceu.
- **Avaliação no instante em que a pergunta sai**: ou entra na contagem, ou não é registrada.

## Requirements

### A retenção

- **FR-16200**: A limpeza diária MUST apagar cada interação da página pública no prazo dela, contado da gravação, e MUST NOT alcançar outra origem.
- **FR-16201**: O corte da limpeza MUST ter um dia de folga, para que, com a rotina diária, nenhuma interação passe do prazo informado ao candidato.
- **FR-16202**: O prazo MUST estar num lugar só, de onde saem o corte, a mensagem ao candidato e a frase da gestão.
- **FR-16203**: Antes de sair, a interação MUST ser somada por Edital, mês, estado e tipo: perguntas, conversas iniciadas, avaliações positivas e negativas.
- **FR-16204**: As partes do Edital citadas nas respostas mostradas MUST ser somadas por Edital, mês e parte, uma vez por resposta. O que o sistema calcula ou acrescenta MUST NOT contar como parte do Edital.
- **FR-16205**: Somar e apagar MUST ser um ato só: ou os dois, ou nenhum.
- **FR-16206**: Duas limpezas ao mesmo tempo MUST NOT contar em dobro nem derrubar uma à outra.
- **FR-16207**: A conversa MUST ser contada pela primeira pergunta dela.
- **FR-16208**: A contagem MUST NOT guardar texto de pergunta ou de resposta, chave de conversa nem instante.
- **FR-16209**: A conversa da sessão MUST terminar antes de a primeira interação dela poder sair, contada do começo, e a pergunta seguinte MUST começar outra, com outra chave.
- **FR-16210**: A leitura dos números MUST somar o que está guardado e o que virou contagem numa consulta só, para que uma limpeza no meio não os mude.
- **FR-16211**: A página "Assistente do Edital" MUST dizer que a retenção existe e que o prazo espera o encarregado, sem dar o requisito por cumprido.

### A página

- **FR-16212**: A página MUST abrir só a quem `pode_gerir_comissao` alcança, e o link MUST aparecer só a quem ela abre.
- **FR-16213**: Os números MUST contar só a página pública.
- **FR-16214**: O resumo MUST trazer conversas, perguntas escritas e sugeridas, respostas mostradas, as sem resposta, quantas avaliações de quantas dizem que esclareceu, e quantas respostas mostradas foram avaliadas.
- **FR-16215**: O filtro padrão, "Merecem atenção", MUST trazer as respostas mostradas em que o assistente não encontrou a informação ou que receberam Não, cada uma uma vez, das mais recentes para as mais antigas.
- **FR-16216**: Os filtros MUST ser quatro: merecem atenção, informação não encontrada, não esclareceu e todas as perguntas, cada um com a quantidade.
- **FR-16217**: Cada pergunta MUST abrir a resposta e os trechos apontados, e MUST dizer quando a resposta é sobre versão anterior do Edital.
- **FR-16218**: A lista MUST ser paginada, e o filtro MUST sobreviver à página.
- **FR-16219**: A tabela por tipo MUST trazer perguntas, esclareceu, não esclareceu e sem avaliação, e MUST fechar com o resumo.
- **FR-16220**: As partes mais citadas MUST vir em ordem, no máximo dez.
- **FR-16221**: A página MUST dizer que as perguntas ficam pelo prazo e que os indicadores abrangem todo o uso do assistente no Edital.
- **FR-16222**: Os estados vazios MUST distinguir: ninguém perguntou; as perguntas já saíram; nenhuma merece atenção; o filtro não achou nenhuma. Os filtros MUST continuar à mão enquanto houver pergunta guardada.
- **FR-16223**: A página MUST NOT oferecer exportação nem gravar nada.
- **FR-16224**: O tipo sem informação MUST se chamar "Informação não encontrada pelo assistente", com o aviso de conferir o Edital antes de concluir que falta.
- **FR-16225**: Filtro ou página desconhecidos na consulta MUST cair no padrão, sem erro.
- **FR-16230**: "Todas as perguntas" MUST trazer toda pergunta da página pública ainda guardada, inclusive as que esclareceram e as que ficaram sem resposta.
- **FR-16231**: A pergunta sem resposta MUST mostrar o que o visitante leu no lugar dela, e MUST NOT mostrar o texto que o GPS barrou.
- **FR-16232**: Os dois percentuais MUST ser calculados sobre as avaliações recebidas e sobre as respostas mostradas, sem arredondar para 0% ou 100% o que não é, e MUST NOT ser apresentados como atendimento evitado.

### As mensagens ao candidato

- **FR-16226**: Quando o assistente não encontra a informação, o painel MUST dizer "Não encontrei essa informação no Edital."
- **FR-16227**: O painel da página pública MUST trazer: "Não informe seu nome, CPF ou outros dados pessoais. Suas perguntas podem ser consultadas pela equipe responsável pela seleção e ficam armazenadas por até 90 dias." O número MUST vir do prazo (FR-16202).
- **FR-16228**: O painel MUST NOT prometer anonimato.
- **FR-16229**: A mensagem de privacidade MUST NOT aparecer no protótipo da gestão nem no Experimentar, que têm outro prazo.

### A experiência

- **UX-4900**: O resumo MUST vir antes da lista, e a lista antes das tabelas.
- **UX-4901**: A 375 px a página MUST NOT rolar de lado.
- **UX-4902**: A pergunta MUST ser lida sem abrir, com o que a trouxe à lista escrito, e não só colorido.
- **UX-4903**: O filtro em uso MUST ser dito ao leitor de tela.
- **UX-4904**: Percentual MUST NOT aparecer sem a quantidade: "78% das avaliações dizem que esclareceu: 231 de 295".
- **UX-4905**: A página MUST dizer o que os números não dizem: pessoas e e-mails evitados.
- **UX-4906**: Tudo MUST funcionar sem script.

## Success Criteria

- **SC-9200**: Os totais de um Edital são idênticos antes e depois da limpeza, da limpeza repetida e de duas simultâneas.
- **SC-9201**: Uma limpeza interrompida depois de apagar não muda nada.
- **SC-9202**: Nenhuma coluna das contagens permite chegar a uma pergunta ou a uma conversa.
- **SC-9203**: Uma presidência acha, sem ajuda, uma resposta com trecho citado que não esclareceu.
- **SC-9204**: Quem não gere a comissão não lê nenhuma pergunta.
- **SC-9205**: A quantidade de consultas da página não cresce com a de perguntas.
- **SC-9206**: O percurso filtrar, abrir e paginar passa num navegador de verdade, a 375 px e em tela larga.

## O que esta spec não resolve, e fica pendente

- **O prazo e quem lê**, com o encarregado (`RA-3`).
- **As cópias de segurança.** O manual de implantação propõe cerca de um ano de pontos de restauração, e eles levam o texto. "Até 90 dias" vale para o GPS, e não para as cópias.
- **O registro no LiteLLM do Ifes**, que o GPS não consegue verificar (FR-15628 da `252`).
- Os demais requisitos da `170`.
- **A redução da demanda da equipe.** A página mede uso e utilidade percebida. O outro lado, as demandas de esclarecimento por 1.000 inscrições em edições comparáveis, se levanta fora do
  GPS, com o setor. Sem ele, nenhum número daqui diz quanto a equipe foi desonerada.
