# Revisão de 02/12/2026 da Visão do Sistema

Esta revisão incorpora à documentação a feature 182, de tratamento institucional das coincidências de CPF, na branch `feat/182-cpf-coincidente-comissao`, em `cb91357c`.

## O que mudou

- A Visão do Sistema ganhou a seção **Coincidências de CPF**, com:
  - a finalidade do tratamento;
  - a abertura automática do caso após o segundo envio;
  - os caminhos de acesso da presidência e do gestor;
  - o reaproveitamento e a complementação de documentos;
  - a consulta cadastral manual;
  - as manifestações, a decisão e a revisão append-only;
  - a explicação de grupo de pessoa;
  - os efeitos sobre inscrições no mesmo Perfil e em Perfis diferentes;
  - a incompatibilidade de identificação, o CPF informado incorretamente e a suspeita de uso indevido;
  - os gates de avaliação, sorteio, classificação, resultado e convocação;
  - a visão individual do candidato e os avisos por e-mail;
  - os cuidados de privacidade, auditoria e retenção.
- O catálogo de mensagens por e-mail passou a citar os avisos de acompanhamento, decisão e revisão relacionados à coincidência de CPF.
- O glossário ganhou os termos **Coincidência de CPF**, **Grupo de pessoa** e **Inscrição efetiva**.
- Foi criado o guia operacional para usuários em `doc/guia-tratamento-de-cpf-coincidente-2026-12-02.md`.

## Como foi conferido

Os cenários S1 a S6 do roteiro da feature e os gates dos fluxos que usam inscrições foram percorridos no ambiente local até 02/12/2026. Foram conferidos:

- mesma pessoa no mesmo Perfil;
- pessoas distintas com o mesmo CPF;
- CPF informado incorretamente;
- possível uso indevido;
- a regra entre Perfis e o teto do Edital;
- decisão sem documento ou manifestação;
- revisão sucessora e preservação da trilha;
- visão individual do candidato;
- avisos por e-mail;
- bloqueios antes de avaliação, sorteio, classificação e publicações dependentes da efetividade.

Nenhuma publicação em produção foi feita.

## Limites registrados

- A consulta cadastral permanece manual; não há integração automática com a Receita Federal.
- O aceite do servidor de correio não comprova leitura; a Área do Candidato é a fonte da ação.
- A política definitiva de retenção dos arquivos, inclusive backups e cópias externas, ainda depende de decisão institucional antes de produção.
- A documentação descreve o funcionamento validado na branch da feature e não anuncia disponibilidade em produção.

# Atualização de 10/12/2026 da Visão do Sistema: a importação da configuração por arquivo (183)

A `main` recebeu o #593 (merge `01abac3c`), que implementou a spec 183: o Edital em elaboração pode partir de um arquivo de configuração no formato `gps.edital.configuracao/1`. A Visão não a descrevia. Esta atualização a descreve contra a `main` em `01abac3c`. A 183 não tem migration e não acrescenta componente de IA ao GPS.

## O que mudou na documentação

- **Seção nova, *Partir de um arquivo de configuração*** (`#importar-configuracao`), na página *Processo, Edital e publicação*, logo depois do reaproveitamento, com sete subseções:
  - os **três pontos de partida** do cartão *Como começar este Edital*, na Identificação com o rascunho vazio (`#importar-pontos-de-partida`);
  - a **conferência que não grava nada**, com a situação em texto e os grupos da tela (`#importar-conferencia`);
  - as **decisões humanas** para o que o edital não diz: hora de Evento, cadastro de reserva, caráter e forma da Etapa, data do fundamento (`#importar-decisoes`);
  - a **confirmação vinculada** ao que foi conferido, válida por duas horas e revalidada por inteiro, com as três saídas — expirou, revisão mudou, rascunho deixou de estar vazio (`#importar-confirmacao`);
  - o **painel *Da importação*** em toda etapa da composição, com a marca *“✓ conferido por”* (`#painel-da-importacao`);
  - a página ***Arquivo de configuração do Edital***, com a *skill* oficial, o esquema e o exemplo para baixar (`#arquivo-de-configuracao`);
  - **o que fica de fora e o que não foi validado** (`#importar-fora`).
- **Frases que ficaram falsas, corrigidas:** o tutorial (passo 2) citava o cartão *Este Edital está vazio* com um só ponto de partida; o aviso *A primeira oferta de cada família é composta do zero* passou a dizer que ela pode partir de um arquivo.
- **Tabelas:** a da Identificação, a do *O que eu consigo configurar?*, a de rotas da gestão e o catálogo de capacidades ganharam a importação; o glossário ganhou *Arquivo de configuração*.
- **Divergências, já corrigidas pelo #595:** esta revisão achou três pontos em que o código fazia menos do que a spec — a página de orientação fora da barra (FR-8555), a identificação que não comparava o título (FR-8525) e a marca única por item, que não deixava outra pessoa registrar a própria conferência (FR-8550). O #595 os corrigiu, e a Visão os descreve já corrigidos: o item *Arquivo de configuração* no grupo Ajuda da barra, antes das Novidades, também na tabela da barra; o aviso do título; e *Marcar que também conferi*. **Este PR deve entrar depois do #595**, para não descrever na `main` o que ela ainda não tem.
- **Revisões, a nota de alcance, a linha do topo e o rodapé** citam esta atualização.

## Como foi conferido

- Leitura direta da `spec.md`, do `ui.md` e do `evidencias.md` da 183 e do código da `main` em `01abac3c`, sem leituras paralelas. Os rótulos vêm dos *templates* (`compor_identificacao.html`, `importar.html`, `importar_conferencia.html`, `importar_conflito.html`, `_painel_da_importacao.html`, `_marca_da_importacao.html`, `arquivo_de_configuracao.html`); as mensagens, de `interface/importacao.py` e `editais/importacao/traducao.py`; os limites, de `config/settings/base.py`; a marca, de `marcar_conferido` em `editais/application/importacao.py`.
- Onde a spec e o código divergiram, valeu o código; as três divergências foram corrigidas no #595, e o texto delas foi conferido contra a branch `fix/183-divergencias` em `72d73e4f`.
- Verificações estruturais da página: nenhum `id` repetido, toda âncora interna com destino, tags fechadas.
- `tests/interface/test_documentacao_do_sistema.py`, `tests/test_vocabulario_dos_documentos_da_convocacao.py` e `tests/novidades/test_catalogo.py` rodaram contra PostgreSQL.

## Limites registrados

- **Não descrito como funcionalidade:** os achados A-1 a A-6 (`doc/achados-importacao-estruturada-2026-12-10.md`) aparecem só como registro, à espera de decisão do usuário.
- **Não validado pela 183:** a sessão cronometrada com a equipe (SC-2968) e a pessoa não técnica que segue a orientação (SC-2967); a *skill* final contra um modelo de linguagem real.
- **Não feito nesta atualização:** nenhuma tela foi percorrida — o percurso no navegador é o das capturas da spec —, a suíte inteira não rodou, os números de *Maturidade* não foram recontados e as Novidades do GPS não ganharam nota.

# Atualização de 11/12/2026 da Visão do Sistema: a vaga acrescida em Perfil com modalidades (184)

A `main` recebeu o #596 (merge `1854b42b`), que implementou a spec 184: a vaga que surge depois da publicação num Perfil de cadastro de reserva com cotas vai à lista que a **sequência de convocação** indica. A spec nasceu do Edital 98/2026, cadastro de reserva com 0 vagas e cotas, cujas vagas surgidas depois não podiam ser convocadas porque a 097 recusava o acréscimo em Perfil com linha de Modalidade (FR-2464 da 097). A Visão ainda dizia que, com cotas, a convocação era feita fora do sistema. Esta atualização descreve a 184 contra a `main` em `1854b42b`, sem decidir nada do que a spec deixou à instituição.

## O que mudou na documentação

- **Quatro seções novas** na ocupação, depois de *A vaga acrescida depois da publicação*:
  - ***A sequência de convocação*** (`#sequencia-de-convocacao`): as duas origens. A **transcrita pela comissão** (incremento A) vale para o Edital publicado sem ela, com o item do Edital, como ato de execução que não muda o publicado. A **publicada no Edital** (incremento B) é declarada na etapa Perfis, conferida pela Revisão, impressa por extenso no documento e usada pela ocupação sem transcrição. A seção traz também as recusas da transcrição, a substituição que preserva as posições consumidas e a regra de que o sistema nunca infere a sequência.
  - ***Acrescentar vagas ao Perfil*** (`#acrescimo-no-perfil`): a conferência vaga a vaga e o **consumo cumulativo** (uma vaga hoje e quatro amanhã dão o mesmo que cinco de uma vez). Também: a concorrência concomitante, que passou a contar as vagas acrescidas da ampla; a vaga devolvida por desfecho, que fica na lista e não consome posição; a reversão; as recusas; e o **desfazimento**, que devolve as posições do acréscimo citado, da última para a primeira (D-005 da 184).
  - ***A chamada feita fora do sistema*** (`#chamada-externa`): a declaração na transcrição; o acréscimo daquele período com a data em que a vaga surgiu; a chamada externa com data original, documento e fundamento, prazo contado da data original e nada enviado à pessoa; as recusas; e *Dar a história por registrada*.
  - ***O que a 184 recusa enquanto a instituição não decide*** (`#sequencia-pendente`). Pela **D-007**, a conferência diz *“Este ato não pode ser confirmado”*, nomeia cada pessoa e não tem botão. Pela **D-009, item 3**, a passagem à posição seguinte por falta de candidato não é executada. A **Retificação da sequência publicada** (FR-8631) ficou fora: o contrato de mutabilidade a declara não retificável. As duas decisões estão descritas como pendentes, com o caminho das perguntas em `homologacao.md`, sem antecipar resposta.
- **Seção nova sobre o `0352163e`**, *O desfecho na ampla torna obsoleta a apuração reservada* (`#desfecho-na-ampla`). A correção é da 016, mas foi achada na revisão da 184 e entrou no mesmo PR. A reservada guarda os efeitos da ampla que leu, fica obsoleta pelo que não leu, e o desfecho na ampla emite no mesmo ato a reservada cuja única causa é essa. A lista de causas de obsolescência da tela da ocupação também a cita.
- **Frases que ficaram falsas, corrigidas.** Em vários lugares a página dizia que, com cotas, a convocação do cadastro de reserva era *“feita fora do sistema”* ou que a repartição estava *“fora do acréscimo”*: os dois resumos do cadastro de reserva, a tabela de decisões da etapa Perfis, o *O que eu consigo configurar?*, a ficha e o verbete do cadastro de reserva, a tabela *Onde ele aparece*, o aviso *Por que Parcial*, a seção da 097, o catálogo de capacidades, o estado por área, as lacunas resolvidas e a tabela do que falta código. A advertência da Revisão foi transcrita como está hoje.
- **Tabelas e glossário:** a matriz de permissões, as rotas da gestão (as cinco da 184), o catálogo (uma linha nova, *Sequência de convocação entre modalidades*, Parcial), os campos da etapa Perfis com o seu *Retificável?* e o glossário (*Sequência de convocação*, e a *Vaga acrescida* sem o “só na ampla”).
- **Maturidade recontada** pelo método da seção, sobre `1854b42b`: 184 pastas, 146 migrations (a 184 acrescentou três: `ocupacao/0006`, `convocacao/0008`, `editais/0034`), 28 módulos, 693 arquivos Python (196,0 mil linhas), 307 templates, 1 415 + 27 testes e 202 + 55 rotas. São **81 tabelas append-only**, três a mais (`ocupacao_sequenciadeconvocacao`, `ocupacao_historiaexternaregistrada`, `convocacao_registrodechamadaexterna`). São **112 gatilhos**, em 42 migrations, sobre 90 tabelas: a busca por texto deu 103, em 41, sobre 81, e se somam os nove da 182 criados por laço. As citações de 78 e 109 na auditoria e no estado por área passaram a 81 e 112.
- **Revisões, a nota de alcance, a linha do topo e o rodapé** citam esta atualização.

## O `CLAUDE.md`

O `M` do provisionamento já dizia **81** com as três tabelas da 184: o próprio commit da 184 (`bb75a927`) o atualizou. Nada mudou ali.

## Como foi conferido

- Leitura direta da `spec.md`, do `plan.md`, do `research.md` (T-008, T-009, T-013, T-015, T-016), da `rastreabilidade.md` e da `homologacao.md` da 184, e do código da `main` em `1854b42b`, sem leituras paralelas. Os rótulos vêm dos *templates* (`_sequencia_do_perfil.html`, `ocupacao_sequencia.html`, `ocupacao_acrescimo_no_perfil.html`, `ocupacao_chamada_externa.html`, `_sequencia_resultado.html`, `_perfil.html`). As recusas vêm de `ocupacao/application/sequencia.py`, `acrescimo_do_perfil.py` e `convocacao/application/externa.py`; a Revisão, de `editais/domain/validation.py`; o documento, de `publicacoes/infrastructure/pdf.py`; a mutabilidade, de `editais/domain/mutabilidade.py`; e o desfecho na ampla, de `convocacao/application/desfechar.py` e `ocupacao/application/selectors.py`.
- Verificações estruturais da página: nenhum `id` repetido, toda âncora interna com destino, tags fechadas.
- `tests/interface/test_documentacao_do_sistema.py` e `tests/test_citacoes_de_requisito.py` rodaram contra PostgreSQL, num banco próprio; `ruff check` e `ruff format --check` passaram.

## Limites registrados

- **Não decidido aqui:** a D-007 (o que prevalece para quem já foi chamado numa reservada e depois alcança a ampla, para chamada pendente e para ocupação confirmada) e a D-009, item 3 (se a posição saltada por falta de candidato fica consumida). A página as descreve como pendentes e diz o que o sistema faz enquanto isso.
- **Não feito pela 184:** a Retificação da sequência publicada (FR-8631), a regra de prevalência e o reenquadramento na ampla (FR-8615, FR-8633).
- **Não feito nesta atualização:** nenhuma tela foi percorrida (o percurso é o do roteiro de homologação da spec, que não foi refeito), a suíte inteira não rodou, e as Novidades do GPS não ganharam nota.

# Atualização de 11/12/2026 da Visão do Sistema: a publicação do resultado da Etapa (185)

A `main` recebeu o #598 (merge `33f60ab1`), que implementou a spec 185: a Etapa de verificação decisória e restrita por modalidade (PPI, PcD) pode ter **publicação própria do resultado**, com a convocação, um resultado preliminar que abre o recurso da Etapa e um resultado definitivo, sem ato de ordenação. O PR passou por análise crítica, por uma revisão do regime (a opção só nas Etapas admitidas, os Eventos criados pelo GPS, a trava da Retificação), por testes de garantia e por uma revisão de UI/UX pela tela. A Visão não a descrevia. Esta atualização a descreve contra a `main` em `33f60ab1`.

## O que mudou na documentação

- **Seção nova, *O resultado próprio da Etapa de verificação*** (`#resultado-da-etapa`), na página *Resultados e recursos*, entre a publicação do resultado do marco e os recursos, com sete subseções:
  - **declarar no Edital** (`#resultado-proprio-declarar`): *Publicar resultado próprio desta etapa*, com *Não* por padrão, só na Etapa decisória e restrita por modalidade; com *Sim*, o GPS cria no Cronograma os quatro Eventos vinculados — convocação, preliminar, recurso e definitiva — e quem elabora define só as datas; o vínculo é marca do Evento (D-001, D-002), sem lixeira no Cronograma; *Não*, ou a Etapa removida, remove os Eventos; a gravação recusa marca órfã, papel repetido e papel faltando, e a publicação confere a ordem dos períodos;
  - **a convocação é a agenda da Etapa publicada** (167), que a página pública passa a chamar *“Convocação para verificação: ‹Etapa›”* (`#resultado-proprio-convocacao`);
  - **a preliminar** parte da convocação, lista *protocolo · Perfil · desfecho*, com três desfechos, e abre o prazo de recurso — no início do período publicado, ou na publicação atrasada, com o fim deslocado pelo atraso (`#resultado-proprio-preliminar`);
  - **a definitiva** espera o prazo e os julgamentos e reavaliações, traz todos os desfechos vigentes e é uma por Etapa; o titular lê a decisão do recurso antes dela (`#resultado-proprio-definitiva`);
  - **o que espera a definitiva** (`#resultado-proprio-dependentes`): a emissão e a publicação da ordem, a relação do sorteio e a convocação, individual e em lote, dos recortes que dependem da verificação, com as quatro recusas; a trava é por recorte, e a ocupação lê a definitiva pendente como obsolescência;
  - **a Retificação não muda o regime quando já há ato dependente**, nos dois sentidos, nomeando o ato (FR-8713, D-003); sem ato dependente, ligar cria os quatro Eventos e desligar os remove; os Editais existentes ficam como estão (`#resultado-proprio-retificacao`);
  - **o mapa do Edital** (127): a Etapa com publicação própria é esperada pela declaração, e quem publica vê a preliminar e a definitiva como providência (FR-8715, D-006) (`#resultado-proprio-mapa`);
  - **as decisões e o que ficou em aberto** (`#resultado-proprio-decisoes`): a **D-007** (a lista pública mantém o desfecho por protocolo, inclusive os negativos, com a avaliação de LGPD da instituição por fazer), a **D-008** (a correção da preliminar só abre prazo para o resultado que publica pela primeira vez) e o ***Não* livre** por decisão do usuário, com a obrigatoriedade como questão em aberto.
- **Frases e tabelas que passaram a citar a 185:** o fluxo do início; o lead de *Resultados e publicações* (a exceção ao “sobre um ato de ordenação”); *O que se pode contestar*; um aviso na agenda da Etapa; as linhas *Agendas* e *Resultados das etapas de verificação* da página pública; o parágrafo das Etapas no mapa do Edital (127), que dizia só *“sem efeito no GPS”*; a tabela da Seleção em *O que eu consigo configurar?*; a matriz de permissões; as rotas da gestão e do portal; o catálogo (uma linha nova, Implementado); o estado por área; o glossário (*Publicação própria do resultado da Etapa*).
- **Pendências registradas, sem decidir:** a linha *Resultado próprio da Etapa: o que a 185 deixou pendente* (a correção que não publica resultado novo e ainda anuncia um prazo; nenhum aviso por e-mail) e a linha *Publicação própria da verificação* nas decisões pendentes (a obrigatoriedade e a avaliação de LGPD).
- **Maturidade recontada** pelo método da seção, sobre `33f60ab1`: 185 pastas, 150 migrations (a 185 acrescentou quatro: `divulgacao/0008`, `editais/0035`, `editais/0036`, `recursos/0005`), 28 módulos, 698 arquivos Python (198,0 mil linhas), 310 templates, 1 424 + 27 testes e 204 + 57 rotas. São **83 tabelas append-only**, duas a mais (`divulgacao_publicacaodaetapa`, `divulgacao_desfechopublicadodaetapa`). São **116 gatilhos**, em 43 migrations, sobre 92 tabelas: a busca por texto deu 106, em 42, sobre 83; somam-se os nove da 182, criados por laço, e um segundo `publicacao_da_etapa_append_only`, que a `divulgacao/0008` cria com o mesmo nome sobre as duas tabelas. As citações de 81 e 112 na auditoria e no estado por área passaram a 83 e 116.
- **Revisões, a nota de alcance, a linha do topo e o rodapé** citam esta atualização.

## O `CLAUDE.md`

O `M` do provisionamento já dizia **83** com as duas tabelas da 185: o próprio PR da 185 o atualizou. Nada mudou ali.

## Como foi conferido

- Leitura direta da `spec.md`, do `research.md` (D-001 a D-008) e do `tasks.md` (T001 a T035) da 185 e do código da `main` em `33f60ab1`, sem leituras paralelas. Os rótulos vêm dos *templates* (`_etapa.html`, `_evento.html`, `resultados_da_etapa.html`, `retificar.html`, `_retificacao_periodos_do_resultado.html`, `portal/resultado_da_etapa.html`, `selecao.html`, `agenda_da_etapa.html`, `acompanhamento.html`); as recusas, de `divulgacao/application/etapas.py`, `definitivas_da_etapa.py`, `publicacoes/application/retificacoes.py` e `editais/domain/validation.py`; o mapa, de `interface/andamento.py`.
- Verificações estruturais da página: nenhum `id` repetido, toda âncora interna com destino, tags fechadas.
- `tests/interface/test_documentacao_do_sistema.py` e `tests/test_citacoes_de_requisito.py` rodaram contra PostgreSQL, num banco próprio; `ruff check` e `ruff format --check` passaram.

## Limites registrados

- **Não decidido aqui:** se toda verificação restrita deve ter publicação própria, sem *Não*, e a avaliação de LGPD da lista com os desfechos negativos (D-007). A página as descreve como abertas.
- **Não feito pela 185:** o aviso por e-mail da preliminar, da definitiva e da decisão do recurso da Etapa; a correção que não publica resultado novo ainda anuncia prazo (pendência da D-008); a T013 segue aberta na lista de tarefas.
- **Não feito nesta atualização:** nenhuma tela foi percorrida (o percurso é o do `quickstart.md` e o da revisão pela tela de 11/12, que não foram refeitos), a suíte inteira não rodou, e as Novidades do GPS não ganharam nota.

# Atualização de 15/12/2026 da Visão do Sistema: a validade do processo seletivo (187)

A spec 187 está no PR #604, aberto, sobre a `main` em `29278f4c`: a validade do processo seletivo passa a ser regra do Edital, declarada na composição e publicada como cláusula gerada, com o início registrado pela comissão, a prorrogação como ato publicado e a condição derivada, que recusa ato novo de provimento depois do término. A Visão não a descrevia. Esta atualização a descreve contra o código da branch em `bff5864a` e entra no mesmo PR, de modo que a página chega à `main` junto com a feature.

## O que mudou na documentação

- **Seção nova, *Validade do processo seletivo*** (`#validade`), na página *Convocação e matrícula*, entre os desfechos e o Requerimento de Matrícula, com um aviso das três peças (regra, fatos, condição), um *Não confunda* (validade × vigência normativa; validade prorrogada × prazo de inscrição prorrogado; expiração × encerramento × cancelamento; registro do início × homologação do resultado) e sete subseções:
  - **a regra** (`#validade-regra`): as três formas, o prazo em meses ou anos, as três formas de prorrogação, a prévia que é a frase do documento, o texto da seção como complemento, a advertência `complemento_da_validade_repete_prazo` e o impeditivo `validade_invalida`, a Revisão, o documento, o degrau 29 (`validity` na raiz, o acervo lido `null`) e “não estruturada não é ilimitada”;
  - **o início** (`#validade-inicio`): registrado pela comissão a partir de uma definitiva vigente ou de um ato externo por referência textual, com a sugestão da mais recente; a data do fato, e não a do registro; a correção por sucessão e as suas recusas;
  - **as contas e a condição** (`#validade-condicao`): de data a data, o fim do dia na zona institucional, a prorrogação sobre o início, e as cinco condições com a frase da gestão;
  - **o que a validade recusa** (`#validade-provimento`): os atos de provimento e os de continuidade, `validade_expirada` e `inicio_da_validade_nao_registrado` por recorte, o instante do ato (a data do ato externo; o dia do fato no acréscimo do Perfil), a trava do Processo, o link da recusa, e a revisão da decisão da 097 (D-002);
  - **a prorrogação** (`#validade-prorrogacao`): a conferência, o documento PDF/A, as recusas, a ausência de prorrogação depois de expirada, a idempotência;
  - **a Retificação da regra** (`#validade-retificacao`): a tabela da D-009, a vigência posterior ao término recusada na publicação, e o Edital publicado sem regra que passa a tê-la (FR-8940);
  - **onde ela aparece** (`#validade-telas`): a página da validade, o Centro, o Andamento e *Minhas atividades*, o encerramento do Processo, o portal e o assistente; o reaproveitamento e a importação, que levam a regra e nunca os fatos;
  - **as pendências** (`#validade-pendencias`).
- **Frases e tabelas que passaram a citar a 187:** a linha do topo; o ciclo de vida (fase 4); o cartão *Convocação em fluxo* e a linha *Implementado* de *Onde o GPS está*; a tabela *Resultado, convocação e documento* em *O que eu consigo configurar?*; a matriz rápida; *A validade do Edital terminou*, em *Se eu mudar isso*; a lacuna da faixa da 129, que dizia que a validade era texto do Edital; a tabela dos pontos do Andamento (127); o bloco *Onde estamos* do Centro; a etapa *Conteúdo* e a tabela de achados da composição; o reaproveitamento (copiado, não copiado, rascunho não vazio); a importação (o que o arquivo traz e o que se grava); a Retificação (o que se faz nascer e a raiz na tabela do alcance); o encerramento do Processo (130), com o item novo e a frase *“Sem nada em aberto”*; o cadastro de reserva, que dizia que a validade não era modelada; a vaga acrescida (097), o acréscimo no Perfil e a chamada externa (184); o *O que não posso* da convocação; a página pública (a linha da validade e as prorrogações em *Edital e documentos*); a matriz de permissões; as rotas da gestão e do portal; o catálogo (uma linha Implementado e uma Lacuna); o estado por área; *Conceitos que o domínio não tem* (o estado “expirado”); o glossário (*Validade do processo seletivo*).
- **Pendências registradas, sem decidir:** a FR-8943 (o sinal na Lista de Processos, não feito), a SC-3105 (os cem pares concorrentes, sem teste), a confirmação jurídica da contagem de data a data e da recusa da prorrogação depois de expirada, a segunda prorrogação quando o Edital não diz quantas vezes (D-007), e a conferência *Ver o que vai mudar* da Retificação, que não antecipa a recusa. Uma linha nova no grupo *Falta código* e outra no grupo *Decisões*; a linha da D-005 da 097 diz que a 187 a revisou para o Edital que estrutura a validade.
- **Ampliação de 15/12, no mesmo PR** (FR-8950 a FR-8962, decisão do usuário de levar a validade às superfícies de gestão): a *Lista de Processos* (129) ganhou a frase da validade em cada Edital e o seletor *Validade*, e a lacuna do catálogo virou *Implementado*; o *Histórico do Edital* passou a mostrar o início, a correção e a prorrogação, que eram gravados sem tela; o *Relatório do Edital* (099) e o PDF ganharam a seção da validade e os documentos de prorrogação; o *Consolidado* (100), a distribuição por condição; a *Agenda* (101), o marco *Término da validade*, e o filtro passou a se chamar *Espécie*; a vitrine, a frase no cartão. Saíram das pendências a FR-8943, a SC-3105 e a conferência *Ver o que vai mudar*, que agora antecipa a recusa; a linha delas no grupo *Falta código* saiu. A tabela *Onde a validade aparece* ganhou seis linhas.
- **Depois da revisão de código da ampliação** (`43517e00`): o link da Agenda para a página da validade só para quem a abre; a frase da Lista com o marco da regra (*“conta da homologação do resultado final”*) e o filtro *“aguardando o início da contagem”*; a frase do recorte com a aba (*“…, na aba Em andamento, mostrando 1–1.”*); o relatório dizendo o início pendente como fato. A *Maturidade* foi recontada sobre `43517e00`: 201,9 mil linhas de Python de aplicação (eram 201,2 mil em `bff5864a`), 1 450 arquivos de teste Python (eram 1 446); os demais números não mudaram, e a medição da suíte da branch entrou no método.
- **Divergência encontrada e corrigida no mesmo PR:** a FR-8912 e a FR-8914 pedem que o registro do início mostre, antes de confirmar, cada definitiva com o recorte e a data, o término e a consequência. A página oferecia cada definitiva só pela data; agora cada opção diz o Perfil, a lista, o início e o término que resulta, e avisa quando a validade já estaria encerrada.
- **Maturidade recontada** pelo método da seção, sobre a branch em `bff5864a`. Antes, o mesmo roteiro reproduziu sobre `33f60ab1`, sem exceção, os números publicados em 11/12. Agora: 187 pastas (a frase passou a dizer as pastas duplas e as que faltam: 012, 133 e 134 em duas; não há 137, 151 nem 173), 153 migrations (a 186, uma: `seguranca/0003`; a 187, duas: `processos/0006`, `divulgacao/0009`), 28 módulos, 711 arquivos Python (201,2 mil linhas), 313 templates, 1 446 + 27 testes e 205 + 58 rotas. São **85 tabelas append-only**, duas a mais (`divulgacao_iniciodavalidade`, `divulgacao_prorrogacaodavalidade`). São **118 gatilhos**, em 44 migrations, sobre 94 tabelas: a busca por texto deu 107, em 43, sobre 83; somam-se os nove da 182, e os nomes criados por laço sobre duas tabelas — o `publicacao_da_etapa_append_only` da 185 e o `validade_append_only` da 187 — contam uma vez por tabela. A 186 não acrescentou tabela append-only, gatilho nem rota. As citações de 83 e 116 na auditoria (o diagrama e o parágrafo das duas camadas) e no estado por área passaram a 85 e 118; o campo `Status` das specs foi recontado (183 de 187 com a linha, 75 `Draft`).
- **Revisões, a nota de alcance, a linha do topo e o rodapé** citam esta atualização.

## O `CLAUDE.md`

O `M` do provisionamento já diz **85** com as duas tabelas da 187: o próprio PR da 187 o atualizou. Nada mudou ali.

## Como foi conferido

- Leitura direta da `spec.md` (FR-8900 a FR-8949, D-001 a D-011, *Clarifications*), de `contracts/tela.md`, `contracts/atos.md`, `data-model.md`, `rastreabilidade.md` e `auditoria-de-ui.md` da 187, da auditoria de origem (`doc/auditoria-validade-do-processo-seletivo-2026-12-15.md`) e do diff do código entre `29278f4c` e `bff5864a`, sem leituras paralelas. Onde a spec e o código divergem, a página descreve o código. Os rótulos vêm dos *templates* (`_validade_na_composicao.html`, `validade_do_processo_seletivo.html`, `centro_do_edital.html`, `convocacao.html`, `ocupacao_chamada_externa.html`, `selecao.html`, `_documentos_do_edital.html`); as frases e as recusas, de `divulgacao/application/validade.py`, `editais/domain/validade.py`, `editais/domain/validation.py`, `interface/andamento.py`, `interface/encerramento.py`, `interface/revisao.py`, `publicacoes/application/retificacoes.py`, `editais/importacao/traducao.py` e `editais/application/reaproveitamento.py`.
- Verificações estruturais da página: nenhum `id` repetido, toda âncora interna com destino, tags fechadas, nenhum `style=`.
- `tests/interface/test_documentacao_do_sistema.py` rodou contra PostgreSQL, num banco próprio.

## Limites registrados

- **Não decidido aqui:** a FR-8943, a confirmação jurídica e o número de prorrogações quando o Edital não o diz. A página as descreve como abertas.
- **Não feito pela 187:** o sinal na Lista de Processos (FR-8943), o teste dos cem pares (SC-3105), a antecipação da recusa na conferência da Retificação, e o passo de conferência do registro do início com o recorte de cada definitiva.
- **Não feito nesta atualização:** nenhuma tela foi percorrida (o percurso é o da `auditoria-de-ui.md` da spec, que não foi refeito), a suíte inteira não rodou, e a nota das Novidades do GPS não é desta atualização. A 186 (autenticação LDAP, #601), que está na `main` desde antes da base, continua sem descrição na página; os números de Maturidade a incluem.

# Atualização de 15/12/2026 da Visão do Sistema: o merge da 187

A spec 187 foi mergeada em 15/12/2026 pelo #604 (`main` em `55d2e9de`), com a ampliação às superfícies de gestão e as correções das duas revisões de código, depois do CI verde nas três fatias. A descrição da página entrou no mesmo PR; esta atualização só registra o merge.

## O que mudou na documentação

- **Onde a página dizia "PR #604" ou "branch da 187"** como estado atual, passou a dizer a `main` em `55d2e9de`: a linha do topo, a abertura da seção *Validade do processo seletivo*, a linha do catálogo, os gatilhos recontados da auditoria, a frase de base da *Maturidade*, a linha de 15/12 do histórico das revisões e a nota de método de *Sobre esta documentação*.
- **As notas de método** que descrevem o que foi lido em `bff5864a` e em `43517e00` continuam como estão: são o registro de quando a descrição foi feita.
- **A linha de 15/12 do histórico** passou a nomear a ampliação e a dizer que as pendências que ficaram são só institucionais: a confirmação jurídica e a D-007 da 187.

## Como foi conferido

- **Os números da *Maturidade* não mudaram.** O primeiro pai do merge é `29278f4c`, a base da branch, e a `main` não tinha nada além dela; os números contados em `43517e00` valem para `55d2e9de`.
- **O guardião da documentação** (`tests/interface/test_documentacao_do_sistema.py`) passou.

# Atualização de 15/12/2026 da Visão do Sistema: o Requerimento de Matrícula dentro da jornada (189)

A spec 189 está no PR #606, sobre a `main` em `55d2e9de` (com a 187 mergeada): o Requerimento de Matrícula passa a ser tarefa da atividade a que pertence. A Visão descrevia a tela como era antes — o envio que ficava na própria página, a atualização em rascunho e a decisão pendente do Processo em estado final no momento *na inscrição*. Esta atualização a descreve contra o código da branch e entra no mesmo PR.

## O que mudou na documentação

- **Subseção nova, *O Requerimento dentro da jornada*** (`#requerimento-na-jornada`), na seção *Requerimento de Matrícula*: uma tabela ato a ato (abrir, guardar, enviar, recusa, revisão, inscrição enviada) nos dois momentos; o destino que sai do estado; a atualização num ato só; a janela da atividade; o que mudou na tela; e um aviso de **Lacuna** para a atualização em rascunho anterior à 189, com o diagnóstico somente leitura e a Q-1.
- **Frases que eram falsas e foram corrigidas:** *“Sempre, desde o rascunho”* (o *na inscrição* fecha com a inscrição); o *O que não pode*, que restringia o Processo em estado final ao momento *na convocação*; a lacuna *“O Requerimento pedido na inscrição não mudou”* em `#requerimento-processo-encerrado` e a frase *“A exceção que resta … decisão pendente”* nos estados do Processo — as duas viraram a decisão tomada; e o diagrama dos estados, que mostrava o sucessor nascendo em rascunho.
- **Frases que passaram a citar a 189:** a linha do topo; o *O que o candidato pode fazer*; o versionamento; o passo 12 da jornada do candidato; a tabela de rotas do portal; a linha *Implementado* do catálogo, mais uma linha de *Lacuna* para o legado; a evidência técnica (`portal/requerimento_na_jornada.py` e o comando).
- **Revisões, o método e o rodapé** citam esta atualização.

## Como foi conferido

- Leitura da `spec.md`, da `research.md` e da `validacao.md` da 189, da auditoria de origem e do código da branch. Os rótulos vêm dos *templates*; as frases, de `requerimentos/application/selectors.py` e `portal/views.py`.
- As telas foram percorridas pela jornada permanente em navegador da feature, a 375, 768 e 1280 px, e não à mão.
- `tests/interface/test_documentacao_do_sistema.py` rodou contra PostgreSQL.

## Limites registrados

- **Não decidido aqui:** a Q-1 (o legado com a escrita fechada). A página a descreve como lacuna.
- **Não feito nesta atualização:** a Maturidade não foi recontada — a 189 não acrescenta migration, tabela append-only, gatilho nem rota; acrescenta dois arquivos Python de aplicação e cinco de teste.

# Atualização de 15/12/2026 da Visão do Sistema: a biblioteca de Modelos de Edital (188), o cancelamento da inscrição (190) e o merge da 189

As specs 188, 189 e 190 foram mergeadas em 15/12/2026, nesta ordem de integração: a 189 pelo #606 (`main` em `341bfa61`), a 188 pelo #605 (`3f1446c9`) e a 190 pelo #608 (`7730d9a4`). A Visão já descrevia a 189 na branch; esta atualização a registra como mergeada e descreve as outras duas, que ela ainda não tinha.

## O que mudou na documentação

- **Seção nova, *Partir de um modelo da instituição*** (`#modelos-de-edital`), depois da importação por arquivo: a referência curada a uma versão publicada de qualquer unidade; as características derivadas; a biblioteca e o detalhe, com a aplicabilidade; o que acontece ao usar (a versão fixada, pelo mesmo núcleo do reaproveitamento, com evento de trilha próprio); o banner com os itens a revisar em seis categorias; a curadoria e a regra de nunca excluir; a segregação (usar o modelo não abre a unidade de origem); o aviso sobre a permissão `modelo:curar` morar no Administrador institucional; e o que fica de fora, com a SC-3130 registrada como não validada.
- **Subseção nova, *A titular pode cancelar a inscrição enquanto o período está aberto*** (`#cancelamento-da-inscricao`), na jornada do candidato: quem e quando, o caminho (consequências, código, declaração, botão), o estado terminal e o ato append-only, o aviso e o comprovante em PDF/A, a nova inscrição, a participação, o que a comissão vê, o portal, o caso de CPF coincidente dissolvido, o fora do escopo e as emendas às specs anteriores.
- **Frases que eram falsas e foram corrigidas:** a do estado da Inscrição (*“não há volta e não há ‘cancelada’”*), a entidade na tabela de entidades (*Rascunho → Submetida*), o *“três pontos de partida”* da Identificação (agora quatro, na composição e na matriz rápida), o *“nove tipos”* do PDF/A (dez, com o comprovante de cancelamento), e *“Branch da spec 189 (PR #606)”*.
- **Frases que passaram a citar as novas:** a linha do topo; o reaproveitamento, com a pergunta sobre um Edital de outra unidade; a barra (*Modelos de Edital*, no grupo Trabalho) e o papel Administrador institucional; as rotas da gestão e do portal; a tabela de telas do candidato; os e-mails (o aviso de cancelamento) e o PDF/A; o catálogo, com três linhas novas; e o histórico das revisões e o rodapé de método.
- **A Maturidade foi recontada** sobre `7730d9a4`: 190 pastas, 86 tabelas append-only (eram 85), 120 gatilhos em 46 migrations sobre 96 tabelas (eram 118, 44 e 94), 156 migrations (eram 153), 719 arquivos Python com 205,2 mil linhas, 323 templates, 1 465 arquivos de teste Python e 27 de JavaScript, 213 rotas da gestão (eram 205) e 62 do portal (eram 58). O roteiro reproduziu antes, sobre `55d2e9de`, os números anteriores sem exceção; a contagem de gatilhos por busca de nome é descrita na própria seção.
- **As Novidades do GPS** ganharam duas notas, uma por PR (#605 e #608), e a frase da página que dizia *“118 notas”* passou a dizer 127. O `README.md` marca as linhas das specs 188, 189 e 190 como mergeadas.

## Como foi conferido

- Leitura das `spec.md`, `data-model.md`, `research.md` e `rastreabilidade.md` da 188 e da 190, e do código da `main` em `7730d9a4`: os rótulos e as frases vêm dos *templates* e da mensagem `cancelamento.txt`; as rotas, de `interface/urls.py` e `portal/urls.py`.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino, e as tags equilibradas. Os guardiões `tests/interface/test_documentacao_do_sistema.py`, `tests/test_readme_acompanha_o_codigo.py`, `tests/test_citacoes_de_requisito.py`, `tests/novidades` e `tests/interface/test_novidades.py` passam (460).

## Limites registrados

- **Não feito nesta atualização:** nenhuma tela foi percorrida, e a suíte inteira não rodou sobre `7730d9a4`. A 188 e a 190 passaram pela CI nas três fatias antes do merge.
- **Não validado:** a SC-3130 da 188 (um elaborador acha e aplica o modelo certo em até cinco minutos). O README registra que a 190 teve teste manual guiado no ambiente local, que esta atualização não refez.
- **Correção de código que esta frente fez ao integrar:** a 188 moveu o corpo da cópia para `copiar_versao`, e a regra de validade da 187, que o merge teria deixado para trás, foi religada ali; a 190 elevou o guardião do lote de PDF/A de nove para dez exemplares. As duas estão nos PRs #605 e #608.

# Atualização de 16/12/2026 da Visão do Sistema: os Comunicados do Edital (192), como previsto

A spec 192 foi mergeada em 16/12/2026 pelo #613 (`main` em `572f3538`). O PR trouxe a auditoria dos comunicados, com as decisões do mesmo dia, e a spec, o plano, os contratos e as 57 tarefas, **sem código**. A página a descreve como *Previsto*: o que está desenhado, e não o que o sistema faz.

## O que mudou na documentação

- **Seção nova, *Comunicados do Edital (192)*** (`#comunicados-do-edital`), depois da validade do processo seletivo, que é o molde do ato:
  - a lacuna de hoje e o que a auditoria achou nos 21 comunicados reais;
  - as duas metades da funcionalidade, a capacidade e a fronteira;
  - o que está desenhado: ato próprio, página única, duas capacidades, tornar sem efeito, a página pública, os estados com a exceção G-1 e a proteção de CPF;
  - um aviso com as duas condições de liberação em produção (L-1, a suspensão real; L-2, a decisão G-2) e a chave desligada;
  - onde está escrito.
- **Frases que passaram a citar a 192:**
  - a linha *Previsto* de *Onde o GPS está*;
  - uma linha *Previsto* no catálogo, no grupo *Publicação e recursos*;
  - uma linha em *Decisões que só o usuário toma*, com a G-2 e a suspensão;
  - o histórico das revisões e o rodapé de método.

## Como foi conferido

- Leitura da `spec.md`, do `plan.md`, dos contratos e do parecer da 192 na `main` em `572f3538`. Não há código a conferir.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino, as tags equilibradas, e os links ao repositório apontam para arquivos da `main`.

## Limites registrados

- **Não feito nesta atualização:**
  - a Maturidade não foi recontada, porque a 192 não acrescenta migration, tabela, gatilho nem rota;
  - nenhuma nota nas Novidades do GPS: pela FR-9478, a nota entra com a liberação em produção, e não com a especificação.
- **Fora desta atualização:** a 191 (#610), a revisão da 185 (#611) e a correção do Cronograma de Edital cancelado (#612), mergeadas no mesmo dia. Foram descritas nas atualizações seguintes, registradas abaixo.

# Atualização de 16/12/2026 da Visão do Sistema: os ajustes na Área do Candidato (191) e o Cronograma do Edital cancelado ou encerrado (#612)

A spec 191 foi mergeada pelo #610 e a correção do Cronograma pelo #612, ambos em 16/12/2026 (`main` em `572f3538`, depois do #611 e do #613).

## O que mudou na documentação

- **Subseção nova, *A pendência de identificação diz por quê, e a data de nascimento tem máscara e calendário*** (`#ajustes-na-area-do-candidato`), na jornada do candidato, depois do cancelamento da inscrição: a tela da pendência com o motivo, o que ela não diz, o destaque só do que pede ação, o selo *Confirme sua identidade*, o desvio uma vez por acesso, o link do comprovante, o cancelamento da 190 como saída, a máscara e o calendário da data, o fora do escopo e o que não foi validado com pessoas (SC-3171).
- **Cronograma interrompido pelo desfecho do Edital** (#612): um parágrafo novo em *Fase do Evento do Cronograma* (`#estados-evento`), a linha *Cronograma* e a de *Agora e próximo* da página pública, e uma linha de *Lacuna* no catálogo para a *Sua situação* do acompanhamento de Edital cancelado, que o #612 deixou de fora.
- **Frases que estavam desatualizadas e foram corrigidas:** o campo de data de nascimento descrito só como texto (agora aponta para a máscara e o calendário); a *Ação de identificação* do CPF coincidente (agora *Confirme sua identidade*, com a nota de que antes era outro rótulo); e a afirmação de que a Área do Candidato era neutra sobre a existência de outra inscrição, que a 191 emenda parcialmente, por decisão do usuário.
- **A Maturidade foi recontada** sobre `572f3538`: 192 pastas, 719 arquivos Python com 205,9 mil linhas, 326 templates e 1 470 arquivos de teste Python (eram 190 pastas, 205,2 mil linhas, 323 templates e 1 465 arquivos de teste). Migrations, tabelas append-only, gatilhos e rotas não mudaram, porque a 191 e o #612 não acrescentam migration, tabela nem rota.
- **As Novidades do GPS** ganharam duas notas (#610 e #612) e a frase da página passou de 127 para 129 notas.

## Como foi conferido

- Leitura da `spec.md` da 191, da descrição do #612 e do código da `main` em `572f3538`: os rótulos e as frases vêm dos *templates* (`identificacao.html`, `inscricoes.html`, `comprovante.html`, `meus_dados.html`, `_cronograma_do_desfecho.html`), de `portal/static/portal/data.js` e de `coincidencias/application/evidencias.py`.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas. Os guardiões `tests/interface/test_documentacao_do_sistema.py`, `tests/test_readme_acompanha_o_codigo.py`, `tests/test_citacoes_de_requisito.py`, `tests/novidades` e `tests/interface/test_novidades.py` passam (466).

## Limites registrados

- **Não descrito aqui:** o #611, que passou a deixar quem elabora escolher o Evento de cada papel da publicação própria da 185. Ele contraria a frase da página de que os Eventos vinculados são criados pelo GPS e de que nenhum canal vincula à Etapa um Evento escolhido à mão; o texto permanece como estava até a revisão própria. A 192, mergeada só como especificação (#613), também não está descrita. Os dois entram na recontagem.
- **Não feito:** nenhuma tela foi percorrida e a suíte inteira não rodou. A SC-3171 da 191, de validação com pessoas, e o percurso do calendário no celular seguem pendentes.

# Atualização de 16/12/2026 (continuação) da Visão do Sistema: a escolha do Evento da publicação própria da 185 (#611)

O #611, mergeado em 16/12/2026 (`af700a2b`, antes do #610), revisou a spec 185: quem elabora passou a escolher o Evento de cada papel da publicação própria, em vez de o GPS criar sempre quatro. A atualização anterior do mesmo dia o deixara de fora e registrara a contradição; esta a resolve.

## O que mudou na documentação

- **Seção *O resultado próprio da Etapa de verificação*** (`#resultado-da-etapa`): reescrita a subseção *Declarar no Edital* (`#resultado-proprio-declarar`) — o rótulo do cartão (*Publicações próprias da etapa*), o seletor de Evento por papel com *Novo Evento neste Cronograma*, as opções que ficam de fora, a posição do Evento criado, o grupo *Recursos administrativos* com a orientação permanente, a recusa da remoção isolada, o desvincular que nunca exclui, o rascunho que grava incompleto e a publicação que não, e o rascunho existente que não muda sozinho. Um aviso conta por que a escolha mudou de mãos.
- **A Retificação** (`#resultado-proprio-retificacao`): as mesmas escolhas, pelo mesmo parcial; adotar troca a marca, criar acrescenta no fim, trocar ou desligar desvincula, e a guarda passa a comparar também o mapa de papéis.
- **Decisões** (`#resultado-proprio-decisoes`): um aviso novo com a D-009 a D-016 e três itens novos em *O que ficou pendente* (importação da 183, Eventos da 182 e Evento criado no fim da Retificação).
- **Frases que estavam desatualizadas e foram corrigidas:** a linha da tabela de configurações (*Publicar resultado próprio desta etapa* virou *Publicações próprias da etapa*, e o GPS não cria mais os Eventos), o glossário, a evidência (D-001 a D-016, T001 a T047) e a frase da Maturidade que dizia que o #611 não estava descrito. O rótulo *Publicar resultado próprio desta etapa* continua na tela de revisão da Retificação (`publicacoes/domain/alteracoes.py`).
- **As Novidades do GPS** ganharam uma nota (#611), e a frase da página passou de 129 para 130 notas.

## Como foi conferido

- Leitura da descrição do #611, da `spec.md` (FR-8711 a FR-8721, SC-3029 a SC-3031), do contrato da jornada e dos *templates* e mensagens do código na `main` em `572f3538`.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas; e os guardiões de documentação, citações e Novidades.

## Limites registrados

- **Nenhuma tela foi percorrida** e a suíte inteira não rodou. As medidas de altura do bloco (661 px antes, 358 px depois, a 1280 px) e as jornadas no navegador (adotar, criar, regularizar o rascunho duplicado, Retificação mista) são da descrição do #611, e não foram refeitas.
- **A 192**, mergeada só como especificação (#613), segue sem descrição.

# Atualização de 16/12/2026 (continuação) da Visão do Sistema: a situação do acompanhamento no Edital cancelado ou encerrado (#616)

O #616, mergeado em 16/12/2026 (`17376a5b`), fez a situação do acompanhamento ler o desfecho do Edital. Era o defeito que a atualização do #612 registrou como lacuna.

## O que mudou na documentação

- **Jornada do candidato**, no passo da situação: um parágrafo e uma tabela com os cinco casos — cancelado sem fato, cancelado com fato, cancelado com convocação aberta, encerrado e desfecho só do Processo.
- **O passo da Etapa restrita** (`#orientacao-do-passo`): um parágrafo dizendo que, com o Edital em estado final, *Falta um passo seu* e *Aguardando a comissão* não aparecem.
- **Catálogo:** a linha *Sua situação, no acompanhamento de Edital cancelado* deixou de ser **Lacuna** e virou **Implementado**. O parágrafo do #612 em `#estados-evento` aponta para a correção, e o glossário da *Situação da inscrição* cita a leitura do desfecho.
- **Lacunas novas, dos achados do PR:** a convocação ainda se registra num Edital cancelado, e o rótulo *Edital cancelado* está fora da lista fechada da FR-1168 da 063.
- **A Maturidade foi recontada** sobre `4c5a4e55`: 206,2 mil linhas de Python de aplicação (eram 205,9 mil) e 1 473 arquivos de teste (eram 1 470). Migrations, tabelas append-only, gatilhos, rotas, módulos e templates não mudaram.
- **As Novidades do GPS** ganharam uma nota (#616), e a página passou de 130 para 131 notas.

## Como foi conferido

- Leitura da descrição do #616 e de `portal/situacao.py` na `main`; as frases vêm das constantes do módulo.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas; guardiões de documentação, citações e Novidades.

## Limites registrados

- **Nenhuma tela foi percorrida** e a suíte inteira não rodou. A prova pela interface (Edital 26/2026 cancelado) é a da descrição do #616.
- **Não descrito aqui:** o #617, correção da 182 mergeada no mesmo dia, que entra na recontagem. Está descrito na continuação seguinte.

# Atualização de 16/12/2026 (continuação) da Visão do Sistema: o Centro do Edital com CPF coincidente pendente (#617)

O #617, mergeado em 16/12/2026 (`869edef8`), corrigiu o Centro do Edital que sumia quando havia caso de CPF coincidente pendente. A atualização do #616 o deixou registrado como não descrito.

## O que mudou na documentação

- **Coincidências de CPF, em `#cpf-coincidente-gates`:** um parágrafo e uma lista com a trava que é das operações, e não da leitura.
  - A Etapa aparece como *Aguarda — Determinar quem participa de <Etapa>*, com a razão da tela e o link para a fila a quem alcança algum caso.
  - O ato anterior sem sucessor (FR-8457 da 182) aparece como *Impedido*.
  - A Etapa governada sem corte continua esperando o corte, e a Mesa continua aberta.
  - Fica de fora o detalhe de antes, ainda sem link para a fila.
- **Centro de Controle:** o item do detalhe de antes passou a dizer que caso pendente não torna a derivação indisponível.
- **A trilha do topo, o histórico das revisões e a nota de conferência** citam o #617. A nota de conferência do #616 deixou de dizer que ele não está descrito.
- **As Novidades do GPS** ganharam uma nota (#617), e a página passou de 131 para 132 notas.
- **A Maturidade não foi recontada:** a de `4c5a4e55` já inclui o #617.

## Como foi conferido

- Leitura da descrição do #617 e do código na `main` em `4c5a4e55`: `interface/andamento.py`, `coincidencias/application/participacao.py`, `coincidencias/application/divergencias.py` e `centro_do_edital.html`. A razão e o rótulo vêm do código.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas; guardiões de documentação, citações e Novidades.

## Limites registrados

- **Nenhuma tela foi percorrida** e a suíte inteira não rodou. A reprodução com o traceback da homologação é a de `tests/interface/test_andamento_com_cpf_pendente.py`, descrita no PR.

# Atualização de 16/12/2026 (continuação) da Visão do Sistema: a regra de CPF coincidente que recusa prazo sem término (#620)

O #620, mergeado em 16/12/2026 (`144240c3`), corrigiu a validação da regra de CPF coincidente da 182. A atualização do #617 o deixou de fora, e o #619 o mencionou como não descrito.

## O que mudou na documentação

- **Coincidências de CPF, nova seção `#cpf-coincidente-prazos`:** o defeito do Edital 101/2026 da homologação e a correção.
  - Os dois prazos da regra (evidência; manifestação e revisão) eram Eventos pontuais: sem término, a decisão da comissão nunca passava a valer e as Etapas continuaram impedidas.
  - A validação agora recusa, na submissão, na publicação e na Retificação, o Evento sem início e término, com um achado por janela e a mensagem que diz o efeito (FR-8405).
  - Na composição da Inscrição, os seletores só oferecem Eventos com término; o pontual já escolhido continua listado, marcado *(sem término)*.
  - Enquanto uma janela não tem início e término, as checagens de ordem entre as janelas não rodam.
  - Pendente: o Edital já publicado com janela pontual não muda sozinho.
- **A trilha do topo, o histórico das revisões, a evidência da página, a nota de conferência e a Maturidade** citam o #620.
- **As Novidades do GPS** ganharam uma nota (#620), e a página passou de 132 para 133 notas.
- **A Maturidade foi recontada sobre `6d9fcb3b` e não mudou:** o #620 só alterou arquivos existentes (719 arquivos Python, 326 templates, 1 473 arquivos de teste).

## Como foi conferido

- Leitura da descrição do #620, do diff de `editais/domain/validation.py` e `compor_inscricao.html`, de `coincidencias/application/participacao.py` e da FR-8405 da `spec.md` da 182.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas; guardiões de documentação, citações e Novidades.

## Limites registrados

- **Nenhuma tela foi percorrida** e a suíte inteira não rodou. O diagnóstico da homologação e a contagem de testes são da descrição do PR.
- **Não verificado:** que retificar o término dos Eventos destrava o caso já decidido do 101/2026. É o caminho que o PR indica.

# Atualização de 16/12/2026 da Visão do Sistema: os Comunicados do Edital (192), implementados

A spec 192 foi implementada em 16/12/2026, na branch da implementação, sobre a `main` em `6d9fcb3b`. A seção deixa de ser *Previsto* e passa a *Implementado, desligado em produção*: a chave `COMUNICADOS_DO_EDITAL` vem ligada fora de produção e desligada nela, até as condições L-1 (suspensão real) e L-2 (a decisão G-2), registradas em `doc/liberacao-dos-comunicados-2026-12-16.md`.

## O que mudou na documentação

- **A seção *Comunicados do Edital (192)*** (`#comunicados-do-edital`): o selo; *O que está desenhado* virou *Como funciona*, com a porta no cartão *Documentos publicados*, o par aviso × comunicado com o canal, a página única com a prévia assinada, o *Tornar sem efeito* com o motivo primeiro, e a exceção G-1 dita como restrita; a evidência ganhou a interface, o código, os guardiões e o registro da liberação.
- **O catálogo**: a linha do comunicado passou a *Implementado, desligado em produção*, com tela, regra e teste.
- ***Onde o GPS está***: a 192 saiu da linha *Previsto* e ganhou linha própria.
- O histórico das revisões e o rodapé de método.

## Como foi conferido

- As telas foram percorridas no banco de demonstração `ps_192_demo`, a 1280 e a 375 px, com três identidades; o relato está em `specs/192-comunicados-do-edital/auditoria-de-ui.md`.
- A suíte inteira contra PostgreSQL, na branch: `make lint check test-pg`, 23 846 passando e 25 pulados, sem falha.

## Limites registrados

- **Não feito aqui:** a Maturidade não foi recontada; foi na atualização de 17/12. A 192 acrescenta o app `comunicados`, uma migration, uma tabela append-only (a 87ª), um gatilho e dez rotas (oito da gestão e duas do portal).
- **Nenhuma nota nas Novidades do GPS**: pela FR-9478, ela entra com a liberação em produção.

# Atualização de 16/12/2026 (continuação) da Visão do Sistema: o CPF coincidente em todo Edital, sem configuração (193)

A spec 193, implementada na branch `feat/193-cpf-coincidente-em-todo-edital` sobre a `main` em `6d9fcb3b` e depois integrada à `main` em `e3eda72b` (a 192 implementada e o #620 descrito), simplifica o tratamento de CPF coincidente da 182 a pedido da área de negócio.

## O que mudou na documentação

- **Coincidências de CPF:**
  - em `#cpf-coincidente-abertura`, o fluxo em todo Edital, sem a seção da composição, sem a regra publicada e sem os Eventos de evidência e de revisão, e o envio do documento até o fim do período de inscrições da versão vigente;
  - em `#cpf-coincidente-fluxo`, a decisão que vale na confirmação e o pedido de revisão que devolve o caso à pendência, qualquer que seja a data;
  - em `#cpf-coincidente-gates`, as duas condições da porta (período encerrado e nenhum caso pendente) e a Etapa que aguarda o fim do período;
  - em `#cpf-coincidente-candidato`, o prazo como fim das inscrições, o atendimento informado no Edital e o aviso operacional sem caixa institucional;
  - em `#cpf-coincidente-auditoria`, a guarda dos arquivos igual à dos documentos da inscrição, sem descarte próprio.
- **O catálogo de mensagens** deixou de dizer que o aviso de decisão cita prazo e canal de revisão.
- **A publicação própria da 185:** o item pendente dos Eventos da regra no seletor foi riscado, porque a regra deixou de existir.
- **Modelos de Edital:** a categoria *contatos* dos itens a revisar deixou de receber item novo.
- **Os dois prazos do Edital** (`#cpf-coincidente-prazos`, do #620): a seção ganhou um aviso de que a 193 a superou — a regra, os dois Eventos e a validação deles saíram; ela fica como registro do defeito do 101/2026.
- **A trilha do topo e o histórico das revisões** citam a 193.
- **O guia** `doc/guia-tratamento-de-cpf-coincidente-2026-12-02.md` foi atualizado para o fluxo simplificado.
- **Depois da revisão de código do #625:** em `#cpf-coincidente-fluxo`, a decisão tomada sob a regra da 182 guarda o prazo de revisão publicado, e o pedido posterior a ele não a reabre.

## Como foi conferido

- Leitura do código da branch: `coincidencias/application/participacao.py`, `evidencias.py`, `instrucao.py`, `revisao.py`, `notificacoes.py`, `interface/andamento.py` e `portal/templates/portal/identificacao.html`. As frases da recusa e da tela vêm do código.
- Testes da spec contra PostgreSQL, descritos no PR.

## Limites registrados

- **Nenhuma tela foi percorrida** e a suíte inteira não rodou.
- **As Novidades do GPS** ganharam a nota da 193 depois do merge do #625, em 17/12, e a página passou de 133 para 134 notas.
- **A Maturidade não foi recontada.**

# Atualização de 17/12/2026 da Visão do Sistema: a Maturidade recontada depois da 192 (#622)

A atualização da implementação da 192 deixou a Maturidade sem recontar. Esta a reconta sobre a `main` em `e3eda72b`.

## O que mudou na documentação

- **Maturidade por domínio** (`#maturidade`), agora *Os números de 17/12*:
  - 29 módulos de domínio (eram 28; entrou `comunicados`);
  - 87 tabelas append-only (eram 86; o comunicado publicado);
  - 121 gatilhos, em 47 migrations, sobre 97 tabelas (eram 120, em 46, sobre 96; `comunicado_append_only`);
  - 157 migrations (eram 156);
  - 737 arquivos Python de aplicação, 209,3 mil linhas (eram 719 e 206,2 mil);
  - 332 templates (eram 326);
  - 1 492 arquivos de teste Python + 27 de JavaScript (eram 1 473 + 27);
  - 221 rotas da gestão (eram 213) e 64 do portal (eram 62).
  - Pastas de especificação (192) e espécies de sinal (8) não mudaram.
- **A camada do banco, na seção das garantias:** a contagem dos gatilhos, que ainda dizia 118 (de 15/12, sobre `55d2e9de`), passou a 121, com 87 append-only.
- **O histórico das revisões e a nota de conferência** registram a recontagem. A entrada da implementação da 192, acima, passou a dizer onde a Maturidade foi recontada.

## Como foi conferido

- O roteiro de *Como cada número foi medido* reproduziu, sobre `6d9fcb3b` e `4c5a4e55`, os números que a seção publicava, e depois contou `e3eda72b`.
- Toda a diferença é do #622: os arquivos novos de aplicação, templates, testes e a migration são todos do app `comunicados` e das telas dele; o #621 e o #623 só mudaram documentação.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas; guardiões de documentação, citações e Novidades.

## Limites registrados

- **A suíte não rodou aqui.** A medição citada é a da branch da 192 (23 846 passando e 25 pulados) e o CI do #622.
- **Só os números mudaram.** A tabela *Domínio a domínio* não ganhou linha para os comunicados.

# Atualização de 17/12/2026 (continuação) da Visão do Sistema: o aceite escrito do risco da G-2 (192)

Esta atualização registra, sobre a `main` em `017a8fa9`, que o usuário aceitou por escrito o risco da G-2 dos Comunicados do Edital. O aceite cumpre a condição de liberação L-2 sem decidir a G-2.

## O que mudou na documentação

- **Comunicados do Edital** (`#comunicados-do-edital`): o quadro de liberação passa a dizer que a produção espera só a suspensão real (L-1, spec 194), e que a L-2 está cumprida pelo aceite. Diz também o que continua valendo: um comunicado com dado pessoal que não seja CPF não tem caminho para sair da página pública.
- **Onde o GPS está**: a linha dos comunicados acompanha.
- **Decisões que só o usuário toma**: a pendência da G-2 registra o aceite, que não a decide.
- **O histórico das revisões** ganha a linha desta atualização.

## Limites registrados

- **A chave continua desligada em produção.** Falta a L-1, e as Novidades continuam sem nota (FR-9478).
- **A Maturidade não muda.** Só documentação.

# Atualização de 17/12/2026 da Visão do Sistema: a suspensão e a retomada das inscrições (194) e a liberação em produção

A spec 194 foi mergeada em 17/12/2026 pelo #629 (`main` em `130a3230`). No mesmo dia, o usuário liberou em produção os Comunicados do Edital (192) e a suspensão: decidiu que a suspensão das inscrições cumpre a L-1 (Q-SUS-10) e estendeu ao motivo da suspensão o aceite escrito do risco da G-2 (QE-4 da 194). As duas chaves, `COMUNICADOS_DO_EDITAL` e `SUSPENSAO_DAS_INSCRICOES`, passam a nascer ligadas em `production.py`, e as notas das Novidades entram na mesma entrega. A página é atualizada sobre a `main` em `e9c017ee`.

## O que mudou na documentação

- **Seção nova, *Suspensão e retomada das inscrições (194)*** (`#suspensao-das-inscricoes`), depois dos comunicados:
  - o porquê (os três caminhos que não serviam e o caso do Edital 116/2025);
  - como funciona: o ato sobre o período, só o Gestor, a página única com a prévia assinada, documento e aviso obrigatórios, a retomada que não estica o prazo e cita a Retificação, o término publicado que encerra sem retomada e a suspensão antes da abertura;
  - a tabela do que acontece durante a suspensão (envio, rascunho, inscrição enviada, páginas públicas, gestão, atos que fecham o conjunto e comunicados);
  - o quadro da liberação, o fora do escopo, as pendências (QE-6 e SC-3405) e a evidência técnica.
- **Comunicados do Edital** (`#comunicados-do-edital`): de *Implementado, desligado em produção* para *Implementado*; o quadro de liberação diz como L-1 e L-2 foram cumpridas e que a G-2 continua sem decisão.
- **Frases que passaram a citar a 194 ou a liberação:**
  - *Onde o GPS está*: os comunicados e a suspensão na linha *Implementado*; a linha *Implementado, desligado em produção* saiu;
  - o catálogo: a linha dos comunicados e uma linha nova da suspensão;
  - *Os e-mails que o sistema envia*: os avisos da suspensão e da retomada;
  - o cancelamento pela titular, que vale também com as inscrições suspensas;
  - o Cronograma (*O que não posso*) e a linha *Inscrição* de *Domínio a domínio*;
  - as rotas da gestão e do portal;
  - *Decisões que só o usuário toma*: a G-2 com o aceite estendido, e a QE-6 da 194;
  - a contagem das Novidades: 136 notas (54 funcionalidades, 21 transformadoras, 111 com exemplo).
- **A Maturidade foi recontada** sobre `e9c017ee`: 195 pastas, 89 tabelas append-only (eram 87), 124 gatilhos em 48 migrations sobre 99 tabelas (eram 121, 47 e 97), 160 migrations (eram 157), 742 arquivos Python com 211,8 mil linhas (eram 737 e 209,3 mil), 333 templates (eram 332), 1 511 arquivos de teste Python + 27 de JavaScript (eram 1 492 + 27), 224 rotas da gestão (eram 221) e 66 do portal (eram 64). Módulos de domínio (29) e espécies de sinal (8) não mudaram.

## Como foi conferido

- O roteiro de *Como cada número foi medido* reproduziu, sobre `e3eda72b`, os números que a seção publicava, e depois contou `e9c017ee`; a diferença foi atribuída merge a merge, contando também `8501a3aa` (a 193), `130a3230` (a 194) e `5b151fa1` (a 195).
- Os rótulos e as frases vêm dos *templates* e de `suspensao_atos.py` na `main`; as decisões, da `spec.md` da 194 e do registro da liberação.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas; guardiões de documentação, citações e Novidades.

## Limites registrados

- **A suíte inteira não rodou sobre `e9c017ee`.** A medição citada é a da branch da 194, sobre o commit mergeado: 24 040 passando e 25 pulados.
- **Nenhuma tela foi percorrida de novo nesta atualização.** As da 194 foram percorridas no banco de demonstração durante a implementação (`specs/194-suspensao-das-inscricoes/auditoria-de-ui.md`).
- **A 195 (#630)**, o correio real em homologação, entrou na contagem e não está descrita.
- **A G-2 continua sem decisão.** O aceite escrito cumpre a L-2; um documento publicado com dado pessoal que não seja CPF continua sem caminho para sair da página pública.

# Atualização de 17/12/2026 (continuação) da Visão do Sistema: o achado de que toda Retificação invalida a publicação das inscrições (#632)

O #632, mergeado em 17/12/2026 (`66a08bf5`), registra um defeito confirmado e não corrigido, em documentação só: `doc/achado-retificacao-invalida-a-publicacao-das-inscricoes.md`. Não há código nele, e por isso não há nota nas Novidades.

## O que mudou na documentação

- **Coincidências de CPF, em `#cpf-coincidente-gates`:** um parágrafo, uma lista e um aviso com o achado.
  - No Edital 101/2026, depois da Retificação nº 4 (só datas), a Prova de Títulos e a Prova de Desempenho Didático ficaram *Impedido*, com a frase *“Existe ato anterior incompatível com a participação vigente…”*.
  - A causa: a assinatura da participação inclui o identificador da versão vigente, e toda Retificação cria versão nova. A publicação das inscrições sem sucessora passa a divergir, e as cadeias seguintes recusam com `ato_anterior_precisa_de_sucessor`.
  - Só morde no Edital com CPF coincidente decidido, porque só ali a publicação lista inscrições substituídas ou sem efeito.
  - O contorno: o Publicador emite a publicação sucessora das inscrições, com motivo. Vale até a próxima Retificação.
  - As três saídas ficam registradas como decisão do usuário, sem escolha.
- **O que ainda precisa evoluir:** uma linha nova em *Atrapalha quem opera*, no grupo 1.
- **A trilha do topo, o histórico das revisões, a evidência da página e a nota de conferência** citam o #632.
- **As Novidades do GPS não mudaram:** nada foi entregue ao usuário final.
- **A Maturidade não mudou:** o #632 só acrescenta um arquivo em `doc/`. A recontagem de `e9c017ee` continua a vigente, e a `main` já recebeu o #630 desde então.

## Como foi conferido

- Leitura do documento do achado e da descrição do #632.
- No código da `main`, por busca, os pontos centrais: o `versao.id` na assinatura de `participacao.aferir`, o filtro de `divergencias.publicacoes_das_inscricoes`, o código `ato_anterior_precisa_de_sucessor` e a gravação da assinatura em `publicar_inscricoes`.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas; guardiões de documentação, citações e Novidades.

## Limites registrados

- **O defeito não foi reproduzido de novo.** A reprodução é a do documento, num teste descartável de 17/12 sobre `34209c49`, que não foi versionado; nenhum teste do repositório cobre o caso.
- **Nenhuma tela foi percorrida** e a suíte inteira não rodou.
- **Não verificado:** que o contorno do Publicador destrava as Etapas do 101/2026 na homologação. Vem do documento.

# Atualização de 18/12/2026 da Visão do Sistema: Minhas atividades de todas as responsabilidades (196) e as correções da auditoria operacional (#637)

A `main` recebeu, em 18/12/2026, a spec 196 (#638, só a spec; #639, #640 e #641, os incrementos A, B e C) e a U1 da auditoria de experiência operacional de 17/12 (#637). O merge do #637 deixou a `main` em `039f37f8`. Nenhum dos PRs mexia na Visão nem nas Novidades; esta atualização os descreve contra esse commit. Nenhum deles tem migration.

## O que mudou na documentação

- **Minhas atividades, em `#minhas-atividades`, reescrita para a 196:**
  - as bases e o texto de cada uma na linha: presidência, alocação à Etapa, alocação à conferência, designação, Publicador, Julgador de recursos, Elaborador e Homologador, administração de acessos e gestão;
  - o que é atribuído e o que é disponível ao papel, e a fusão de um ato sobre um objeto numa linha (as Retificações do mesmo Edital ficam separadas);
  - os grupos *Requerem sua ação*, *Se for preciso*, *Impedidas* e *Aguardando prazo*, o resumo e os filtros;
  - a origem de toda data e a regra de *Vencida*;
  - o custo por papel, a exceção dos Processos encerrados e a matriz conferida por teste;
  - um aviso novo, `#minhas-atividades-instruir`, com o achado abaixo;
  - a lista do que fica fora por decisão, e do que espera o usuário.
- **Ações disponíveis, em `#acoes-disponiveis`:** um aviso diz que a faixa saiu da Lista em 18/12, e o resto passa a descrever como ela foi de 30/10 a 18/12. Acompanham a Lista recortada, a matriz de capacidades e o glossário.
- **O Centro de Controle:**
  - a regra do Gestor: num Processo com presidência ativa, a condução não é "sua" para ele, que a lê em *Com outros papéis* e com o link do ato;
  - as duas providências novas, *Instruir N recursos admitidos* e *Incluir N pessoas na agenda publicada*.
- **Do #637:**
  - na Retificação (`#retificacao-contrato`), a opção vazia única e o contador que abre em *"Nenhum campo alterado ainda"*;
  - em encerrar o Edital, a lista do que o Centro mostra em aberto;
  - no recurso, o retorno da decisão;
  - na página do Processo, o botão *Encerrar o Processo* quando todos os Editais são finais, que é a exceção decidida pelo usuário.
- **O membro sem alocação e o Gestor**, na tabela das negativas: a frase sem a ressalva e o que o Gestor passa a ver.
- **O que ainda precisa evoluir:**
  - o achado entra em *Atrapalha quem opera*;
  - a validação da 196 com pessoas (SC-3609) entra na lista de validações;
  - entra uma linha de problemas resolvidos para a 196 e uma para o #637.
- **As Novidades:**
  - duas notas: *Tudo o que depende de você, numa página só* (#639–#641, melhoria transformadora) e *Resolvido: a Retificação só conta o que você realmente mudou* (#637, correção relevante);
  - o #637 tem sete correções e um PR só cabe numa nota; a nota é a da Retificação, que gravava valor diferente do que a opção dizia;
  - o registro de curadoria ganhou três grupos `[[sem_nota]]`: os PRs de documentação que traziam notas (#609, #615, #618, #619, #621, #623, #628), o correio de homologação (#630) e a liberação dos comunicados e da suspensão (#634);
  - o roteiro voltou a dizer *"Nada pendente"*, e a contagem da página passou a 138 notas.
- **A trilha do topo, o histórico das revisões e a nota de conferência** citam a atualização.

## O achado, e a correção do mesmo dia

A providência *"Instruir N recursos admitidos"*, nova na 196 (FR-9819), é de quem conduz.

- **O link:** leva à peça do recurso, ou à lista de recursos quando há mais de um.
- **A recusa:** as duas telas chamam `require_permission(ator, recursos_admitir.PERMISSAO)` (`_peca_para_julgar` e `recursos_do_edital`, em `interface/views.py`). Quem preside sem o papel de Julgador vê a linha e é recusado ao segui-la, o que contraria a FR-9840.
- **O teste:** `test_instruir_o_recurso_e_de_quem_conduz_e_decidir_e_do_julgador` confere a linha para a presidente sem papel, mas não abre o destino.
- **A Visão já descrevia a limitação:** "Na tela, instruir pede também o papel de julgador", em `#recursos`.
- **Registrado, e não corrigido:** a correção é decisão do usuário.

## Como foi conferido

- **Leitura:** as descrições dos PRs #637 a #641, a `spec.md` e o `cobertura.py` da 196.
- **Os rótulos citados** vêm dos templates na `main` em `039f37f8`:
  - `minhas_etapas.html`, `lista.html`, `confirmar.html`, `processo_detalhe.html` e `recurso.html`;
  - as frases de cobertura, de `interface/atividades.py`.
- **Novidades:** o roteiro `scripts/rascunhar_novidades.py` antes e depois da curadoria, e `tests/novidades`.
- **A página, depois de editada:** nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas.
- **Guardiões:** os de documentação e de citações.

## Limites registrados

- **Nenhuma tela foi percorrida** nesta atualização; as sessões que implementaram as percorreram.
- **A suíte inteira não rodou aqui.**
- **O achado não foi reproduzido na tela:** vem da leitura do código.
- **A Maturidade não foi recontada.** A 196 acrescenta `interface/prefiltros.py` e `interface/cobertura.py`, e o #637, `interface/em_aberto.py`, sem migration nem tabela.

## A correção do achado (18/12/2026, #643)

- **O que mudou:** em `_providencias_da_instrucao` (`interface/andamento.py`), a providência passa a ser *Impedida* para quem responde pela condução sem o papel de julgar:
  - sem link;
  - com a razão *"Hoje a instrução fica na tela de julgamento do recurso, que só abre para quem julga recursos"*;
  - com *"o GPS não identifica quem resolve"*, a forma que a FR-9818 dá a quem não tem a quem pedir.
- **Sem recomendar a concessão do papel de Julgador.** A primeira versão do #643 dizia *"resolve quem administra os acessos da unidade"*. A revisão apontou que isso empurrava a presidência a acumular o papel de Julgador, que fica fora da cadeia de quem avaliou. Por decisão do usuário de 18/12, a linha passou a dizer só onde a instrução está.
- **A evolução fica registrada** em `doc/achado-instrucao-do-recurso-na-tela-de-julgamento.md` e em *Atrapalha quem opera*: permitir a instrução a quem tem a responsabilidade, preservando a separação de funções.
- **Quem conduz e julga** continua com a linha em *Requerem sua ação* e com o link.
- **A tela da peça não foi aberta a quem só conduz:** isso daria a fundamentação do candidato a quem não tem papel que a conceda.
- **O teste:** `test_instruir_o_recurso_e_de_quem_conduz_e_decidir_e_do_julgador` passou a seguir o link de quem julga (200) e a exigir a linha impedida de quem não julga. Ele reprova o código anterior e passa com o novo.
- **Na Visão:** o aviso `#minhas-atividades-instruir` passa a descrever a correção. A linha do link para a recusa sai de *Atrapalha quem opera* e entra nos problemas resolvidos, e a evolução que falta entra em *Atrapalha quem opera*.

## A tela própria de instrução do recurso (18/12/2026, spec 197)

A implementação da spec 197 (#646) resolve o achado do #643: a instrução ganha tela própria, aberta a quem tem a responsabilidade, sem o papel de julgar.

- **As telas:**
  - *Instruir o recurso …*, a tela de um recurso;
  - *Recursos a instruir*, a lista dos recursos em curso de um Edital.

  As duas abrem pela base da gestão da comissão (gerir a comissão ou presidir o Processo). A permissão de julgar não é exigida e não basta.
- **O que a tela mostra:**
  - o protocolo do recurso, o objeto, a situação, o que já foi anexado e se há parecer a anexar;
  - a fundamentação e os documentos, só a quem pode anexar documento (a base e a permissão de consultar inscrições).

  Ela nunca mostra quem recorreu, o protocolo da inscrição, o texto do parecer, a admissibilidade nem a decisão além da situação. As duas decisões de acesso são do usuário, de 18/12 (Q-INS-1 e Q-INS-2 da spec).
- **A trilha:** cada abertura de recurso em curso registra *"Leitura do recurso para instruir"*, com a base e o escopo, sem conteúdo.
- **A peça de quem julga:** perdeu o formulário e ganhou o link *Instruir este recurso*.
- **Minhas atividades e o Centro:** *"Instruir N recursos admitidos"* volta a ser ação para quem conduz, com ou sem o papel de julgar, e leva à tela nova. A linha impedida do #643 e a razão dela saem.
- **Na Visão:**
  - `#recursos`: o aviso *"Na tela, instruir pede também o papel de julgador"* dá lugar à tela de instrução;
  - `#minhas-atividades-instruir` e o catálogo das providências: descrevem a 197;
  - *Atrapalha quem opera*: a linha sai e entra nos problemas resolvidos;
  - *Revisões* e *Onde esta documentação não alcança*: uma linha cada.
- **Sem migration:** a Maturidade não muda.

**Como foi conferido:** pelos testes de `tests/interface/test_tela_de_instrucao.py` e pelos afetados de recursos, interface, treinamento e performance, contra PostgreSQL.

### A pendência de instruir, pelo que o GPS sabe que falta (18/12/2026, 197)

No C08, o navegador mostrou um recurso contra a publicação: não tem parecer, e a presidência sem a permissão de consultar inscrições não anexa documento. Mesmo assim, a linha lhe pedia ação. O usuário decidiu que não ter anexo não é, por si só, pendência.

- **A linha** passa a existir só para o recurso com o parecer atacado a anexar (FR-9964). O recurso contra a publicação e o recurso com o parecer já anexado não geram linha para ninguém.
- **A página do Edital** ganhou *Recursos a instruir*, a porta para anexar por iniciativa (FR-9965).
- **A saída B do usuário** (impedimento à presidência quando só o Gestor pode anexar um documento necessário) não dispara: o GPS não tem sinal de "documento necessário", porque a fundamentação é texto livre.
- **Na Visão:** o catálogo das providências e os avisos `#minhas-atividades-instruir` e da instrução em `#recursos`.

# Atualização de 18/12/2026 da Visão do Sistema: as linhas 9 e 87 de Minhas atividades (196)

A 196 deixara três linhas da matriz de cobertura pendentes à decisão do usuário. Em 18/12 ele autorizou duas: alocar membros à Etapa (linha 9) e o comunicado em rascunho (linha 87). A terceira, a publicação das inscrições (linhas 20 a 22), continua pendente. Esta atualização foi escrita na branch `claude/196-linhas-9-e-87`, sobre a `main` em `13b96316`, junto com o código.

## O que mudou na documentação

- **No Centro de Controle**, a tabela dos verbos ganhou a linha *Etapa (196)*: *“Alocar membros à Etapa”*, quando há inscrição sem avaliador e ninguém da comissão está alocado à Etapa. A linha substitui *“Distribuir”* e leva às alocações do Processo.
- **Em Minhas atividades**, a tabela das bases:
  - na **Presidência**, entram a alocação e o comunicado em rascunho dos Processos que a pessoa preside;
  - em **Elaborador · Homologador**, entra *“Continuar o comunicado em rascunho”* para quem elabora comunicado, com o título e quem o alterou por último, onde a chave dos comunicados está ligada.
- **A nota de pendências** passou a listar só as linhas que continuam à espera. Uma lista nova registra o que saiu delas em 18/12 e por quê:
  - o custo da alocação, que não ganhou consulta nova;
  - a revisão da FR-9402 da 192, que passou a admitir Minhas atividades entre as leituras de apresentação.
- **A trilha do topo, o histórico das revisões e a nota de conferência** citam a atualização.

## Como foi conferido

- **Rótulos:** vêm do código da mesma branch (`interface/andamento.py`, `interface/atividades.py`).
- **Testes da página:**
  - `tests/interface/test_minhas_atividades.py` (a alocação);
  - `tests/interface/test_minhas_atividades_comunicado.py` (o comunicado, com a chave ligada e desligada, o escopo e cada base).
- **Custo:** medido em `tests/performance/test_minhas_atividades_em_escala.py`. A pontuação continua em 33 consultas por Edital presidido, o teto; uma leitura à parte das alocações dava 34.

## Limites registrados

- **As telas não foram percorridas no navegador**, nem o C03, em que a rastreabilidade da 196 situa a linha 9 (depois de constituir a comissão).
- **Nenhum cenário de treinamento traz comunicado em rascunho** na carga: a linha 87 continua na coluna *Falta (CEN-1)* da rastreabilidade.

# Atualização de 18/12/2026 da Visão do Sistema: a publicação das inscrições devida (196, linhas 20 a 22)

O usuário decidiu cobrar em Minhas atividades a publicação das inscrições, a última linha pendente da matriz da 196 que dependia dele. A atualização foi escrita na branch `claude/196-publicacao-das-inscricoes`, empilhada sobre a `claude/196-linhas-9-e-87`, junto com o código.

## O que mudou na documentação

- **Em *Publicar as inscrições* (148):**
  - as três naturezas deixam de ser chamadas de "opcionais": são "que nenhum passo do certame exige";
  - um parágrafo e uma tabela novos, `#publicacao-das-inscricoes-devida`, dizem quando cada publicação aparece como devida, inclusive a exceção do Edital cuja análise vem depois da classificação, em que só a relação de recebidas é cobrada.
- **Em Minhas atividades:**
  - a base do Publicador ganha a publicação das inscrições;
  - as pendentes perdem as linhas 20 a 22;
  - a lista do que saiu delas em 18/12 ganha um item.
- **No Centro de Controle:**
  - a tabela dos verbos ganha a linha *Inscrições (196)*;
  - fica dito que, para quem não tem ação própria, o Centro abre na fase Inscrições enquanto a publicação estiver devida.
- **A trilha do topo, o histórico das revisões e a nota de conferência** citam a atualização.

## Como foi conferido

- **Rótulos:** vêm do código da mesma branch (`interface/andamento.py`).
- **Testes:**
  - `tests/unit/interface/test_andamento_situacoes.py`, para a regra;
  - `tests/interface/test_minhas_atividades_inscricoes.py`, para a página.
- **Custo:** em `tests/performance/test_minhas_atividades_em_escala.py`, 24, 33 e 128 consultas por Edital presidido, os mesmos de antes.

## Limites registrados

- **As telas não foram percorridas no navegador.**
- **O Centro muda a fase em que abre** para quem não tem ação própria, enquanto a publicação estiver devida. Os testes dos cenários C06 e C08 e o do encerramento foram ajustados a isso.

# Atualização de 18/12/2026 da Visão do Sistema: as Novidades dos PRs #645, #647, #648, #649 e #650

Os cinco entraram na `main` em 18/12. A curadoria deu destino a cada um:

- **#647 e #648** (Minhas atividades: Etapa sem avaliador, comunicado em rascunho e a publicação das inscrições devida) juntam-se à nota *Tudo o que depende de você, numa página só*, que já citava a 196.
- **#649** (a tela própria de instrução do recurso, spec 197) ganha a nota *Instrua o recurso numa tela própria, sem precisar julgá-lo*: melhoria, relevante, com exemplo.
- **#645** (os cenários C21, C22 e C23) ganha uma nota incremental, presa a `CENARIOS_DE_TREINAMENTO`, como a dos cenários da 134.
- **#650** (a espera do teste da jornada do Requerimento) vai para o `[[sem_nota]]` dos testes: nada muda para quem usa.

O roteiro voltou a dizer *"Nada pendente"*. Na Visão:
- a contagem das Novidades foi atualizada;
- a seção dos cenários de treinamento passa a dizer *vinte e três* e ganha as linhas do C21, do C22 e do C23.

**Conferido:** `tests/novidades` e as citações passaram, e a página não tem `id` repetido nem âncora sem destino. Nenhuma tela foi percorrida.

# Atualização de 18/12/2026 da Visão do Sistema: o que vem depois de cada ato (198, incremento A)

Esta atualização documenta o incremento A da spec 198, a continuidade depois do ato (OP-1 do plano da auditoria de 17/12). O incremento B, as ações por intenção, espera a validação com a equipe.

## O que mudou na documentação

- **Seção nova, `#continuidade-depois-do-ato`**, logo depois da 139. Ela descreve:
  - o bloco "Em seguida", tirado da composição do Centro e recortado pela frente que o ato move;
  - as seis formas de retorno do inventário: Centro, marco, bloco, bastão, série e fora;
  - a publicação do resultado da Etapa, que agora fica na gestão;
  - a trilha das telas da Etapa, que passa pelo Edital;
  - o que fica aberto.

## Como foi conferido

- O guardião `tests/interface/test_continuidade_dos_atos.py` confere as 129 rotas que aceitam `POST` na gestão.
- `tests/interface/test_em_seguida.py` confere o bloco nas telas da Etapa.
- No C22, `test_minhas_atividades_nos_cenarios.py` passou a seguir a publicação até a resposta.
- Os diretórios afetados foram rodados contra PostgreSQL.

## Limites registrados

- Ninguém da equipe percorreu o retorno ainda. O roteiro da Parte 2 da validação (C05 e C22) está em `specs/198-*/validacao-com-a-equipe.md`.

# Atualização de 21/12/2026 da Visão do Sistema: modelos de etapa e o mapa do Edital (199)

Esta atualização documenta a spec 199 (COMP-2 do plano da auditoria de 17/12), depois dos merges dos protótipos da COMP-1 (#655), da spec (#656) e da implementação (#657), com a `main` em `2ba04624`.

## O que mudou na documentação

- **Seção nova, `#modelos-de-etapa`**, na página *Etapas, comissão e avaliação*, antes do barema. Ela descreve:
  - os seis modelos e o *Em branco*, e a marca de sugestão;
  - as três decisões que o modelo não responde, o aviso com *Confirme*, *Complete* e *Ajuste*, e a confirmação que acompanha a configuração;
  - a recusa só na submissão, fora da conferência da publicação;
  - o *Novo Evento neste Cronograma* no cartão;
  - o mapa *Como este Edital vai andar* na Revisão (âncora `#mapa-do-certame`);
  - a advertência da Etapa classificatória que nenhum marco usa, decidida pelo usuário em 21/12;
  - o que fica aberto.
- **O que torna um Edital publicável:** a linha *O marco fecha* ganha, na coluna *Avisa*, o `classificatory_stage_outside_milestones`.
- **Novidades:** 142 notas, de 15/09 a 21/12, com a nota da 199.
- **Cabeçalho e histórico das revisões:** a linha da 199.

## Como foi conferido

- As afirmações da seção foram conferidas no código da `main` em `2ba04624`: os modelos e as decisões críticas em `editais/domain/modelos_de_etapa.py`, a recusa em `publish_edital.py`, os rótulos nos templates da composição e do mapa.
- O roteiro de curadoria das Novidades diz *"Nada pendente"*. O #654, de documentação com notas, entrou no grupo desses PRs em `curadoria.toml`.
- `tests/novidades` e `tests/interface/test_documentacao_do_sistema.py` passaram.

## Limites registrados

- A *Maturidade* não foi recontada. Os números continuam os de 17/12, sobre `e9c017ee`; a 199 acrescenta uma migration (`editais/0038`) e uma tabela mutável, e a 196 a 198 também entraram depois dessa contagem.
- Nenhuma tela foi percorrida para esta revisão. O teste visual da 199 foi feito antes do merge, no PR #657.

# Atualização de 21/12/2026 da Visão do Sistema: quem faz o quê no Centro (161)

Esta atualização documenta a spec 161, segunda entrega do estudo "Minhas atividades" de 12/11, depois do merge do #660, com a `main` em `4595bd04`.

## O que mudou na documentação

- **Seção nova, `#quem-faz-o-que`**, logo depois do Centro de Controle. Ela descreve:
  - quem vê o bloco: quem já vê "Onde cada lista está";
  - as frentes, que são as fases do Centro, e as linhas, que são as mesmas providências, com "Quem pode:" e a base de cada nome;
  - as Etapas com os alocados e as pendentes na Mesa, a conferência e a designação;
  - o "sem ninguém", contado uma vez por ausência, e o que não conta;
  - a nota do Gestor, a demonstração sem vínculo e o vocabulário que o bloco não usa;
  - o resolvedor de responsáveis, peça comum para a MA-2, e a leitura da comissão alinhada ao andamento (D-011 da 161);
  - o que fica aberto: o SC-2297, os achados A-1 e A-2 de `doc/achado-comissao-suspensa-e-deriva-do-orcamento.md`, e o "GPS não identifica quem resolve" de Minhas atividades, deixado à MA-2.
- **Novidades:** 143 notas, de 15/09 a 21/12, com a nota da 161; o parágrafo da curadoria registra o #658 e o #659.
- **Cabeçalho e histórico das revisões:** a linha da 161.

## Como foi conferido

- As afirmações da seção foram conferidas no código da `main` em `4595bd04`: o resolvedor em `interface/responsaveis.py`, a composição em `interface/quem_faz_o_que.py`, o parcial `_quem_faz_o_que.html` e os tetos de `tests/performance/test_andamento_em_escala.py`.
- O bloco foi percorrido no navegador antes do merge, no banco de demonstração com C08, C12, C16 e C17, a 1440 e a 375 pixels.
- O roteiro de curadoria das Novidades diz *"Nada pendente"*. O #658, de documentação com nota, entrou no grupo desses PRs em `curadoria.toml`, e o #659, spec da MA-2 sem implementação, ganhou registro próprio.
- `tests/novidades`, `tests/interface/test_documentacao_do_sistema.py` e `tests/test_citacoes_de_requisito.py` passaram.

## Limites registrados

- A *Maturidade* não foi recontada. A 161 não acrescenta tabela nem migration.
- Ninguém da equipe percorreu o bloco (SC-2297).

# Atualização de 21/12/2026 da Visão do Sistema: o que eu conduzo e está com outra pessoa (200, MA-2)

Esta atualização documenta a spec 200, a MA-2 do plano de evolução de Minhas atividades, depois dos merges do #663 (a documentação da 161) e do #664 (a implementação), com a `main` em `bee52e21`.

## O que mudou na documentação

- **Seção nova, `#aguardando-outros-responsaveis`**, dentro de Minhas atividades. Ela descreve:
  - quem vê o grupo: a presidência ativa e, sem presidência ativa, o Gestor;
  - as linhas: as providências *Pendente* e *Obsoleto* de outro papel, nos Editais publicados que a pessoa conduz, sem repetir linha dos outros grupos;
  - com quem: o papel no texto do Centro e os nomes do resolvedor da 161, ou a ausência na frase da 161;
  - "Ver no Centro", que abre o Centro com o bloco "Quem faz o quê neste Edital" já aberto, na frente do ato;
  - as datas sem "Vencida" e no passado quando passaram;
  - o resumo com "N com outros responsáveis", que conta para o limiar de cinco linhas (decisão do usuário de 21/12, T033: "Sim, como está"), e os filtros;
  - a nota de cobertura e o custo, com os tetos do resolvedor;
  - o que fica aberto: o SC-4110, de validação com pessoas, e a ideia de nomear quem elabora Retificações na linha de *Impedidas*, registrada para o usuário decidir.
- **Minhas atividades:** o título cita a 200; a tabela "A página" ganha a linha do grupo, e o resumo e os filtros dizem o que mudou; a lacuna "o que está com outra pessoa" passa a dizer só o que continua fora, os atos de antes da publicação.
- **A seção da 161:** deixa de dizer que a linha impedida sem quem resolva é pergunta da MA-2, e diz o que a 200 decidiu; o resolvedor, "peça comum", passa a dizer que a MA-2 o lê.
- **A seção antiga "Quem faz o quê neste Edital" (161), com o selo *Previsto*,** saiu: descrevia a spec ainda sem código, e repetia o id `quem-faz-o-que` da seção implementada.
- **Novidades:** 144 notas, de 15/09 a 21/12 (57 funcionalidades, 60 melhorias e 27 correções; 22 transformadoras, 72 relevantes e 50 incrementais; 118 com exemplo), com a nota da 200; o parágrafo da curadoria registra o #663.
- **Cabeçalho e histórico das revisões:** a linha da 200.

## Como foi conferido

- As afirmações da seção foram conferidas no código da `main` em `bee52e21`: `interface/atividades.py` (o grupo, o resumo, os filtros e a nota de cobertura), `_atividade_com_outros.html`, `interface/responsaveis.py` (a memória da requisição) e os tetos de `tests/performance/test_minhas_atividades_em_escala.py`.
- O grupo foi percorrido no navegador antes do merge, no banco de demonstração com C04 e C08, a 1280, 1024 e 375 pixels.
- O roteiro de curadoria das Novidades diz *"Nada pendente"*. O #663, de documentação com nota, entrou no grupo desses PRs em `curadoria.toml`, e o motivo do #659 passou a apontar a nota do #664.

## Limites registrados

- A *Maturidade* não foi recontada. A 200 não acrescenta tabela nem migration.
- Ninguém da equipe percorreu o grupo (SC-4110).

# Atualização de 21/12/2026 (pendências) da Visão do Sistema: a 201, a 202, a 195, o achado do #636 e a Maturidade recontada

Esta atualização fecha o que ficou sem descrição depois dos merges de 17 a 21/12, com a `main` em `a67a5b34`. Foi levantada cruzando os PRs mergeados depois do #642 com a Visão, o CHANGELOG e as Novidades.

## O que mudou na documentação

- **Seção nova, `#modelos-do-gps`**, dentro de *Partir de um modelo da instituição*: a 201 (#662, #665). Ela descreve:
  - o que é: modelos de Edital que vêm com o próprio GPS, versionados com o código, sem Edital publicado;
  - o que há hoje: **o catálogo está vazio** (`MODELOS = ()`) e a seção da biblioteca diz *"Esta versão do GPS ainda não traz modelos."*; cada modelo real entra num PR próprio depois da revisão de domínio, e **quem revisa é pergunta aberta ao usuário (Q-MR-6)**;
  - onde o modelo mora: arquivo por versão no código, preso por dois resumos SHA-256; sem migration e sem tabela;
  - a data-âncora, as datas calculadas em dias corridos e as marcas *"antes de hoje"* e sábado ou domingo;
  - o que acontece ao usar: o núcleo da cópia partido em dois, o evento *"Criação a partir de modelo do GPS"*, o banner e os itens a revisar da 188;
  - o que o modelo nunca traz, e o que a verificação prova: compatibilidade, e não adequação.
  - O catálogo de capacidades ganhou a linha *Modelos do GPS* como *Parcial*, e a tabela de rotas, as duas da gestão. A lista *o que fica de fora* da 188 passou a dizer que o deslocamento por data de referência existe só para o modelo do GPS.
- **O método do sorteio**, em `#sorteio`: a 202 (#668). *Quando a ocorrência acontece* é um campo de data e hora no fuso institucional; o gravado e o publicado não mudam; gravar sem mexer preserva o valor, até os segundos; *Conferir na Caixa* lê o instante da tela; as três recusas falam a língua de quem compõe. Fica de fora, para decisão do usuário, o aviso de que o dia escolhido não é dia de extração da Loteria Federal.
- **Os avisos aos candidatos**, em `#correio-real-em-homologacao`: a 195 (#630). Na homologação, todo e-mail vai ao Mailpit, e o destinatário de `CORREIO_REAL_PERMITIDOS` recebe também pelo SMTP institucional; a produção recusa o mecanismo; a ordem segura de atualização (código antes da conta no `.env`).
- **O que ainda precisa evoluir:** uma linha nova em *Atrapalha quem opera* com o achado da configuração do Edital que o GPS aceita em silêncio (#636): sete pontos, de M-1 a M-7, e a nota de que nenhum virou escopo.
- **A trilha do topo** deixou de dizer que o incremento A da 198 está "na branch": ele foi mergeado (#653). Passou a citar a 195, a 201, a 202 e o #636.
- **A Maturidade foi recontada** sobre `a67a5b34` (antes de contar, o roteiro reproduziu, sobre `e9c017ee`, os números publicados): 203 pastas de especificação (eram 195), 161 migrations (a `editais/0038`, da 199), 758 arquivos Python com 218,6 mil linhas (eram 742 e 211,8 mil), 343 templates (eram 333), 1 548 arquivos de teste Python e 28 de JavaScript (eram 1 511 e 27) e 228 rotas da gestão (eram 224). Tabelas append-only (89), gatilhos (124), módulos (29) e rotas do portal (66) **não mudaram**.
- **As Novidades do GPS** ganharam uma nota, a da 202 (145 notas; 61 melhorias; 73 relevantes; 119 com exemplo).
- **O registro da curadoria** guarda o #665 como *sem nota* (o catálogo da 201 entra vazio) e o #666 e este PR (#670) entre os PRs só de documentação. O #630 já estava registrado como *sem nota*.

## Como foi conferido

- Leitura das descrições do #662, #665, #668, #630 e #636, do documento do achado e do código da `main`: `editais/referencia/catalogo.py`, `editais/domain/referencia.py`, `editais/application/modelos_de_referencia.py`, `modelo_de_referencia.html`, `modelos_de_edital.html`, `interface/urls.py` e `interface/forms.py` (`instante_do_sorteio`).
- A recontagem: o roteiro de *Como cada número foi medido* sobre `e9c017ee` (reproduziu 195, 89, 124 em 48 sobre 99, 160, 29, 742 com 211,8 mil, 333, 1 511 + 27, 224 e 66) e sobre `a67a5b34`. A diferença foi atribuída arquivo a arquivo: oito pastas, uma migration, 16 arquivos Python, dez templates a mais (onze novos e o `_acoes_disponiveis.html` apagado), 37 de teste Python e um de JavaScript, quatro rotas da gestão.
- O roteiro de curadoria (`scripts/rascunhar_novidades.py`) listava três PRs pendentes (#665, #666 e #668); agora cada um tem destino.
- A página, depois de editada: nenhum `id` repetido, nenhuma âncora sem destino e as tags equilibradas; guardiões de documentação, citações e Novidades.

## Limites registrados

- **Nenhuma tela foi percorrida** e a suíte inteira não rodou. As provas no navegador da 202 e do #630 são das descrições dos PRs. O achado do #636 foi lido, e as afirmações dele sobre o código não foram relidas.
- **A 201 não tem nota nas Novidades**, por decisão registrada na curadoria: o catálogo vem vazio, e uma nota agora anunciaria o que ainda não existe. É escolha de curadoria, e a decisão de revisá-la é do usuário.
- **A 203 (o Guia do GPS, #669) entrou na contagem e não está descrita**: é só especificação, plano e tarefas, com perguntas respondidas pelo usuário em 21/12.
- **A 198, incremento B (#661), não está mergeada**: é rascunho, e o texto da Visão dele está na branch.
- **Não verificado:** que o guardião do arquivo recusa um modelo real, porque não há nenhum; o que se exerce é o modelo sintético de teste.

# Atualização de 21/12/2026 da Visão do Sistema: as ações por intenção no Centro (198, incremento B)

Esta atualização documenta o incremento B da spec 198, as ações por intenção (OP-2 do plano da auditoria de 17/12). Em 18/12 ele esperaria a validação com a equipe; em 21/12 o usuário o adiantou (*"quero avançar, comece pelo incremento B"*), e a validação passa a olhar o cartão no sistema. O PR fica em rascunho até ela.

## O que mudou na documentação

- **Subseção nova, `#acoes-por-intencao`**, dentro de `#continuidade-depois-do-ato`. Ela descreve:
  - o cartão "Precisa fazer outra coisa?", que reparte o conjunto de ações da 104 em cinco intenções;
  - o que não aparece, nem em texto;
  - a linha de quem conduz e não pode, com o papel;
  - as ações que saem de "Ações e consultas do Edital" e de "Interromper o Edital".
- O aviso "O que a 198 deixa aberto" deixou de dizer que o B espera a validação.

## Como foi conferido

- `tests/interface/test_acoes_por_intencao.py` confere a repartição sem banco.
- `tests/integration/treinamento/test_acoes_por_intencao_nos_cenarios.py` confere o cartão no HTML, no C02, no C13 e no C14, por papel, com as chaves desligadas, e que o Centro custa as mesmas consultas com e sem ele.

## Limites registrados

- Ninguém da equipe viu o cartão. O roteiro da Parte 1 da validação está em `specs/198-*/validacao-com-a-equipe.md`.
- O C13 não constitui comissão: a "presidência sem papel na unidade" do roteiro não existe nele sem montá-la à mão.

## Decisões do usuário sobre a revisão do #661 (21/12/2026, *"Aceito as duas"*)

- **O aviso sem nada a avisar sai do cartão.** "Aviso aos candidatos" só aparece com resultado publicado ou chamada comunicada por publicação, pelos critérios das duas telas que avisam. Para quem envia aviso, isso custa até duas consultas `EXISTS`, medidas e presas em teste. Sobre a `main` com o #660 (161), o detalhe mede 62 no sorteio e 75 na pontuação, com os dois blocos, e os tetos ficaram em 75 e 90.
- **"Retomar as inscrições" continua também ao lado do estado das inscrições.** É a única exceção à regra de um lugar só (FR-10023).
- A primeira dobra a 1440 × 900 continua aberta. O teste dela está preparado no navegador, como falha esperada estrita.
- **A chamada sem resultado vigente** (segunda decisão de 21/12). A revisão achou esse estado alcançável. O critério do cartão ficou como estava, e a página "Avisos aos candidatos" passou a listar as chamadas comunicadas por publicação a quem conduz, levando à convocação do marco, onde está a prévia. A chamada não conta para quem só publica resultado. A lista custa à página três consultas, medidas e presas em teste.

# Atualização de 22/12/2026 da Visão do Sistema: a 198, incremento B, mergeada

O #661 (as ações por intenção no Centro) saiu do rascunho e entrou na `main` em 22/12/2026 (`f1e05d17`), por decisão do usuário, com a CI verde nas três fatias.

- **A primeira dobra a 1440 × 900 continua aberta**, e o usuário aceitou entrar assim: o cartão começa em y = 931 no C13 do Elaborador, e o teste que mede isso segue como falha esperada estrita (UX-1701 contra R-011).
- **A validação com a equipe continua pendente.** O que mudou é só que o cartão já está no sistema para ela olhar.
- A trilha do topo, a linha da 198 no README e a frase da Maturidade que dizia "segue em rascunho" foram corrigidas. O texto do incremento B na Visão não mudou.

# Atualização de 22/12/2026 da Visão do Sistema: os seis primeiros modelos do GPS (201)

O #672 entrou na `main` em 21/12/2026 (`34b2bf56`) com seis modelos no catálogo que o #665 entregara vazio. Esta atualização fecha a documentação da 201.

## O que mudou na documentação

- **`#modelos-do-gps`**: saiu o aviso "Hoje o catálogo está vazio" e entrou a tabela dos seis modelos, com o edital de referência e o que cada um traz. O texto diz quem propôs e quem aprovou a revisão de domínio, e por que os modelos do 14/2026 e do 114/2026 ficaram fora.
- **A linha dos modelos do GPS na tabela de capacidades** passou de Parcial a Implementado.
- **A frase sobre a falta de Administrador institucional** dizia que a biblioteca fica vazia. Isso só vale para a seção dos modelos da instituição.
- **Novidades**: a nota dos modelos que vêm com o GPS (#665 e #672). O #665 saiu do registro *sem nota*, que previa a nota para quando entrasse o primeiro modelo revisto.
- **README** e `specs/201-modelos-de-referencia-do-gps/tasks.md` (T053).

## Como foi conferido

Sobre a `main` em `fa4268be`, num banco recém-criado e sem Edital publicado:

- a biblioteca mostra "A instituição ainda não disponibilizou modelos de Edital." e, logo abaixo, os seis modelos do GPS;
- o modelo por sorteio sem reserva, com as inscrições abrindo em 01/02/2027, mostrou as 15 datas calculadas e gravou no Edital vazio;
- na Revisão do Edital derivado, o único impedimento é a extração do sorteio, que o modelo não traz por desenho (FR-10407);
- a submissão, depois de declarada a extração, **não foi percorrida à mão**: quem a prova são os testes. `tests/integration/editais/test_modelos_de_referencia.py` e `tests/interface/test_modelos_de_referencia.py` passaram contra PostgreSQL (58 casos).

## Limites registrados

- **Achado no mapa da Revisão (199), corrigido pelo #682 no mesmo dia.** O marco por sorteio que usa o método comum do Edital aparecia como "ordem pela nota final". `_resumo_do_marco`, em `interface/mapa_do_certame.py`, decidia só pelo `drawMethod` do marco, que é nulo quando o método é o comum; quem diz a forma da ordem é `orderProduction`. Alcançava os três modelos do GPS por sorteio e qualquer Edital configurado do mesmo jeito. O erro era do texto do mapa: a classificação e o documento não usam essa função.
- **SC-4209, a validação com a equipe, continua pendente**, e a Q-MR-6 (quem revisa as próximas versões) também.
- A Maturidade não foi recontada.

# Atualização de 22/12/2026 da Visão do Sistema: o PDF/A do resultado da Etapa e da prorrogação da validade

O resultado da Etapa (185) e a prorrogação da validade (187) já nasciam em PDF/A, mas o veraPDF não os conferia. Os dois entraram no lote do CI e na FR-8150 da 178, por emenda, e o achado de 16/12 (`doc/achado-pdfa-da-185-e-da-187-fora-do-verapdf.md`) foi encerrado. Nenhum escritor mudou.

- A tabela de `#documentos-em-pdfa` ganhou os dois, e também o comunicado (192), a suspensão e a retomada das inscrições (194), que já estavam no lote e faltavam nela.
- A contagem de tipos, que a página ainda dava como dez, passou a quinze.
- Sem nota nas Novidades: nada muda para quem usa.

# Atualização de 22/12/2026 da Visão do Sistema: a QE-6 da suspensão das inscrições, decidida

O usuário decidiu em 22/12/2026 a QE-6 da spec 194: com as inscrições suspensas, quem já enviou a inscrição e está num caso de CPF coincidente **continua podendo mandar o documento de identificação**. É a recomendação da spec, e o que o código já fazia desde o merge da 193; nenhum comportamento mudou.

- A linha da QE-6 saiu de *Decisões que só o usuário toma*, e a seção da suspensão passou a dizer a regra em vez da pendência. Ali resta a SC-3405, a validação com pessoas.
- A spec a encodou na FR-9663, e o guardião que impede os demais atos de lerem a suspensão passou a cobrir o app das coincidências.
- **Nenhuma tela foi percorrida**, porque nenhuma mudou.

# Atualização de 22/12/2026 da Visão do Sistema: os nomes da U2

A U2 (#679, `main` em `c5faecb9`) deu um nome só a cada ato e nomes que dizem o canal às páginas de aviso, comunicado e publicação. A tabela está em `doc/decisao-um-nome-para-cada-ato-2026-12-22.md`. A Visão ainda citava os rótulos antigos.

- **Trocado onde o texto cita a tela da gestão**: os cinco atos, os gestos e os botões do marco inteiro, as conferências, as mensagens de sucesso, as quatro páginas e a mensagem de convocação. O parágrafo *A linguagem*, em `#centro-de-controle`, passa a dizer que o nome é um só no Centro, em Minhas atividades e na tela do ato.
- **Ficou onde a palavra é o conceito** (a ordem, o corte, a apuração, a comunicação que faz o prazo correr), nas frases que o domínio devolve, nos diagramas do domínio, no portal ("Resultados divulgados", "Comunicação enviada em") e nos relatórios ("Sem comunicação enviada").
- **Ficou também onde o texto conta o que era**: as tabelas de correção da 128, da 133, da 135 e da 141, as medições da 142 e as linhas antigas das Revisões.
- Nenhuma âncora mudou: as 565 `id` são as mesmas, na mesma ordem.

# Atualização de 22/12/2026 da Visão do Sistema: o município do candidato (205)

Descrita na branch `claude/gps-address-collection-config-18d4f4`, antes do merge.

- Seção nova, "O município do candidato: uma pergunta só", ao lado do Requerimento de Matrícula: onde se pergunta, como a resposta é reaproveitada e quem a lê.
- O conceito "Relatório do Edital" ganhou a "Distribuição geográfica dos inscritos", no todo e por curso, na página e no PDF.
- **Pendente:** a confirmação do encarregado de dados e o teste com o público. Os números da Maturidade não foram recontados.
- **A nota das Novidades não foi escrita.** Pela curadoria, ela só entra depois que o PR estiver na `main`.

# Atualização de 22/12/2026 da Visão do Sistema: a 205 mergeada

- A trilha e o README deixam de dizer que o município do candidato (205) está em branch: o #687 entrou na `main` em `97c7b486`.
- **Novidades:** cinco notas novas (o município dos inscritos, as ações por intenção no Centro e três correções); a dos nomes em maiúsculas e a das tabelas do PDF são as do #699. A nota da renúncia à vaga (208) espera os quatro PRs.

# Atualização de 22/12/2026 da Visão do Sistema: os nomes em maiúsculas nas publicações

O nome de cada pessoa passou a sair em maiúsculas, com a acentuação, nas publicações de inscrições, resultado, convocados e agenda da Etapa (#688) e na relação de habilitados do sorteio (#691). Base: `main` em `c334e8f9`.

- Seção nova, `#nome-nas-publicacoes`, ao lado dos documentos em PDF/A: onde vale, o que acontece com o que já estava publicado e por que a relação do sorteio é diferente. A linha da relação em "O que é público, e onde" leva a ela.
- **Relações de sorteio de bancos de demonstração**, publicadas antes da mudança, acusam divergência na verificação. Recrie o banco antes de demonstrar o sorteio.
- **As Novidades ganharam duas notas**: a dos nomes, e a das tabelas dos PDFs (#689, #692 e #693), que corrigiram o cabeçalho sobreposto, o cabeçalho sozinho no pé da página e a página em branco.
- As páginas públicas e os PDFs foram vistos com nomes extensos antes do merge. A Maturidade não foi recontada.

# Atualização de 22/12/2026 da Visão do Sistema: a renúncia à vaga pelo portal (208)

Descrita na branch `claude/208-4-renuncia-de-quem-aceitou`, antes do merge dos quatro PRs.

- Seção nova, `#renuncia-a-vaga`, na página da convocação: como a pessoa renuncia, o que a comissão registra, o alcance, quem já aceitou e o que fica guardado.
- **O selo é Parcial, e não Implementado**: a função está desligada em produção até as respostas institucionais PN-1 a PN-7.
- "Desistir pelo portal" sai das lacunas e do que faltava da 156. Aceitar pelo portal continua lacuna.
- **Pendente:** o leitor de tela e o teste com o público. Os números da Maturidade não foram recontados; as tabelas append-only passam a 91 no merge.
- **A nota das Novidades não foi escrita.** Pela curadoria, ela só entra depois que os PRs estiverem na `main`. Os rascunhos dos tutoriais estão em `specs/208-renuncia-a-vaga/rascunho-dos-tutoriais.md`.

# Atualização de 22/12/2026 da Visão do Sistema: o telefone exigido no envio da inscrição (206)

Descrita depois do merge do #701, sobre a `main` em `ab90453a`.

- Seção nova, `#telefone-do-candidato`, ao lado da do município: o que o envio exige, o que é um telefone, de onde vem o número já preenchido, o que acontece com as inscrições já enviadas e quem o lê.
- Na jornada do candidato, os passos "Preenchimento" e "Envio" deixam de descrever o telefone como estava e levam à seção.
- **As Novidades ganharam uma nota**, a do telefone no detalhe de cada inscrito.
- **Pendente:** registrar a finalidade onde a instituição registra o tratamento de dados; medir quantas inscrições enviadas estão sem telefone. Os números da Maturidade não foram recontados.
- A tela, as recusas, a revisão e o detalhe na gestão foram vistos no navegador antes do merge; o número já preenchido e o envio até o comprovante, só pela suíte.

# Atualização de 23/12/2026 da Visão do Sistema: o recurso do marco em duas respostas (209)

Descrita depois do merge do #704, sobre a `main` em `02d89f01`. A 209 não tem migration.

- A subseção da janela recursal, em *Recursos*, ganhou a âncora `#recurso-do-marco` e foi reescrita: a pergunta "Cabe recurso contra o resultado deste marco?", com duas respostas, obrigatórias e sem padrão, no lugar das "três respostas distintas". Diz o que a 209 entregou: o rascunho grava sem a resposta, e o Edital não publica; a Retificação também não publica com marco sem resposta, e declara qualquer das duas; o conteúdo já publicado sem resposta é lido como "não cabe pelo sistema"; nenhum recurso novo nasce sem prazo.
- O roteiro "Definir a classificação", a tabela de campos do marco, a tabela do que o Edital pode declarar e o glossário passaram a usar os rótulos da tela.
- A "Declaração de encerramento do prazo recursal" saiu de onde era descrita — a conferência do gesto do marco e as regras do definitivo —, e a tabela das recusas de publicação perdeu `publication_deadline_declaration_required`; `publication_deadline_declaration_refused` passou a valer para toda declaração enviada.
- A linha "Prazo recursal não declarado" saiu das advertências do encerramento do Edital, e a situação correspondente, da confirmação do encerramento do Processo.
- Na Retificação, o recurso do marco deixou de ser descrito como "pode nascer se admitir recurso".
- As recusas da interposição trazem as frases novas: "O Edital não prevê recurso contra este resultado pelo sistema…" e "Não há prazo de recurso aberto para este resultado agora…".
- Em *Modelos do GPS*, o modelo do bolsista aparece na **versão 2**, com o que mudou.
- **As Novidades ganharam uma nota**, a das duas respostas sobre o recurso.
- **Não reconferido:** a hipótese "[a validar]" do prazo contra o Resultado de Etapa quando só uma lista reservada foi publicada. O texto passou a dizer que, desde a 209, não se recorre sem prazo aberto, e que o caso não foi reconferido.
- **Pendente:** a leitura do cartão por quem elabora Editais (SC-5104); a pergunta de produto sobre a página pública do resultado, que não diz nada quando o Edital declara que não cabe recurso (registrada em `doc/achado-recurso-oferecido-no-silencio-do-marco.md`). Os números da Maturidade não foram recontados.
- Nada foi visto no navegador nesta atualização: os rótulos e as frases foram copiados do código na `main`, e a tela foi vista antes do merge, na verificação da 209 (`specs/209-recurso-do-marco-em-duas-respostas/verificacao.md`).

# Atualização de 23/12/2026 da Visão do Sistema: a linha do topo volta a ser uma linha

A linha acima do título da página *Início* dizia, em 13/11, a data e a base da documentação. Desde dezembro cada entrega acrescentou um trecho a ela, que chegou a cerca de 4.300 caracteres, com commits e branches, antes de a página dizer o que é o GPS.

- A linha passou a dizer só a data da última atualização, com o link para a tabela de *Revisões*. Um comentário no HTML avisa que a entrega nova entra na tabela e neste arquivo, e não ali.
- **A tabela de *Revisões* ganhou quatro linhas** que só existiam na linha do topo e neste arquivo: a 198, incremento B (#661), a 205 (#687), a 206 (#701) e a 209 (#704).
- Nenhuma descrição do produto mudou, e não há nota nas Novidades.

# Atualização de 23/12/2026 da Visão do Sistema: a convocação, em cinco PRs (211, 214, 215, 159 e 208)

Descrita depois dos merges do #710, do #712, do #711, do #713 e do #714, sobre a `main` em `261ec74f`. Nenhum deles tem migration.

- **211 (#710), seção nova `#nao-atendimento-sem-resposta`**: o gesto dos vencidos só alcança quem devia algo pelo GPS e não enviou nada; o não atendimento um a um é recusado a quem respondeu; o aceite e a regularização exigem o Requerimento enviado; "Anexar" no lugar de "Enviar" no documento da inscrição; e o inventário só de leitura. Corrigidos os trechos que a regra tornou falsos: o roteiro, a tabela dos gestos, a dos desfechos, os conceitos, as providências de *Minhas atividades*, o índice do recorte e a pergunta sobre o aceite antes do Requerimento, que deixou de ser lacuna.
- **215 (#714), seção nova `#conferencia-com-uma-decisao`**: a página única da conferência, a resposta do lugar que vale para o Edital, quem assina e o botão único. Os rótulos das seções da 140 e da 159 ficam como história, com a remissão.
- **Correção da 159 (#712)**, na mesma seção (`#enter-nao-convoca`): o Enter, a recusa que fica no campo e o registro que trocava a publicação oficial.
- **214 (#711), seção nova `#pagina-da-convocacao`**: as situações da página do candidato e *Onde você está*. É a primeira de três entregas. A frase de conclusão da 154, o próximo passo e o contato da 156 deixam de constar como só especificados.
- **208 (#713)**: a oferta recolhida, a alternativa na frase da consequência e a tela final com os dados e o andamento. A seção deixa de dizer "antes do merge".
- **As Novidades ganharam cinco notas**: a conferência com um botão, o não atendimento, a página do convocado, a desistência pelo portal (com `requer_configuracao`, porque a chave está desligada em produção; reúne os PRs da 208, que estavam sem nota) e o Enter.
- **Pendente:** as leituras por pessoas de cada spec e o inventário da 211 em homologação. Os números da Maturidade não foram recontados.
- Nada foi visto no navegador nesta atualização: rótulos e frases foram conferidos no código da `main`, e as telas, vistas antes de cada merge, na verificação de cada spec.

# Atualização de 23/12/2026 da Visão do Sistema: os grupos de prioridade (204), o sorteio sem erro (207) e os eventos ao ifes-ads (210)

Descrita sobre a `main` em `261ec74f`, depois dos merges do #700, do #705 e do #709.

- **204, seção nova `#grupos-de-prioridade`**, na página de classificação: o exemplo do corte, o que acontece da composição à convocação, a diferença para a Modalidade e a leitura jurídica que espera a procuradoria. *Modelos do GPS* deixa de dizer que a 204 não está implementada; os dois modelos que dependem dela continuam fora do catálogo.
- **207, seção nova `#sorteio-sem-erro`**: a data que vale, o estado, o caminho, as regras usuais e "Como sairá no Edital". A tabela do que se declara passou aos nomes novos dos campos. Os trechos que contam entregas anteriores guardam os nomes da época.
- **210, seção nova `#eventos-ao-ifes-ads`**, em *Segurança, auditoria e privacidade*: os cinco eventos, o dado pessoal de cada um, como o envio funciona e o que falta para ligar.
- O catálogo de capacidades ganhou três linhas.
- **As Novidades ganharam duas notas**, a dos grupos e a do sorteio. Ficam sem nota, com o motivo, o #709 (desligado, e sem efeito para quem opera) e o #706 (operação do servidor).
- **Pendente:** a confirmação da procuradoria (204); o teste com três pessoas e com leitor de tela (207); o encarregado de dados, a política de privacidade e a homologação com o ifes-ads (210). Os números da Maturidade não foram recontados: as seis tabelas append-only da 210 não estão neles.
- Rótulos e frases foram conferidos no código da `main`, e as três seções, vistas no navegador, no computador. As telas do produto não foram abertas nesta atualização.

# Atualização de 23/12/2026 da Visão do Sistema: a conferência do não atendimento em lote (211, #717)

Descrita depois do merge do #717, sobre a `main` em `adcd4773`. Não há migration.

- A seção `#nao-atendimento-sem-resposta` ganhou o item `#conferencia-do-nao-atendimento`: o botão da lista só confere, e o registro é o da conferência, com ou sem complemento.
- Corrigidos o roteiro, a tabela dos gestos, a do que se faz em lote, o conceito de desfecho, o texto da 125 sobre a prévia e a linha da Maturidade que ainda dizia "todos os vencidos num gesto".
- **Novidades:** a nota da 211 passou a citar o #717 e a dizer que os nomes e o texto se conferem antes. É a mesma mudança para quem opera, no mesmo dia, e não uma nota nova.
- **Não implementado:** a tabela compacta e a matriz de decisões da [auditoria do lote](../../doc/auditoria-nao-atendimento-em-lote-2026-12-23.md), que esperam as decisões da seção 7 dela.
- Rótulos e frases foram conferidos no código; a tela do produto não foi aberta nesta atualização.

# Atualização de 23/12/2026 da Visão do Sistema: o quadro do atendimento à convocação (216, #719)

Descrita sobre a branch da 216, antes do merge do #719. Não há migration.

- **Seção nova, `#quadro-do-atendimento`**, depois da 143: os cinco grupos, o sinal de cada documento, os filtros, a lista do que falta acima de sete itens e a página de cada pessoa (`#pagina-da-pessoa-convocada`), que substitui o cartão. O selo é *Parcial*: falta a validação com pessoas.
- **A conferência do não atendimento em lote** passa a ser descrita como página própria, na mesma âncora de antes.
- Corrigidos os trechos que falavam do cartão da chamada, do título *Chamadas praticadas* e da seção *Não atendimento de quem não enviou nada*: o roteiro, a tabela dos gestos, a correção da convocação, a seção da 143, a tabela por papel, a condução dos documentos, o conceito de desfecho, a renúncia, o catálogo de capacidades, a Maturidade e a lacuna do último envio. As duas pendências da 143 que a 216 resolveu saíram da lista do que ficou aberto.
- **155:** o impedimento por pessoa chamada diz quantas são e a situação do prazo.
- **As Novidades ganharam uma nota**, a do quadro.
- **Pendente:** a SC-5909 e a SC-5910, com pessoas. Os números da Maturidade não foram recontados.
- As telas foram vistas no navegador na verificação da 216, com 100 convocados (`specs/216-quadro-do-atendimento/verificacao.md`).

# Atualização de 24/12/2026 da Visão do Sistema: o atendimento à convocação (214 e 217, #721 a #726) e as correções da fase final (#727)

Descrita sobre a `main` em `2e4eab76`, depois dos sete merges.

- **Seção nova, `#como-a-pessoa-atende`**, depois do quadro da 216: as cinco respostas do Edital, o lugar da publicação, o que impede publicar, o que quem convoca completa e o que não muda no Edital publicado antes. Reúne a orientação da 214 (#722) e a declaração da 217 (#724), com o recebimento no balcão (`#recebimento-presencial`, #725). O selo é *Parcial*: falta o teste com pessoas.
- **Seção nova, `#aviso-da-convocacao`** (#723): o e-mail que nasce com a publicação, o que ele não leva, o reenvio e o que o despacho relê.
- **`#pagina-da-convocacao`** (#721): o próximo passo como título, as situações novas da tabela e o fim da lacuna que dizia faltarem duas entregas.
- **`#modelos-do-gps`** (#726): a versão nova dos seis, com a resposta de cada um e as contagens de documentos.
- **`#nome-na-conferencia`** (#727): o nome, o prazo e o efeito na vaga, com as correções menores do mesmo PR.
- **Cenários de treinamento:** são vinte e cinco, com o C24 e o C25.
- **Corrigidos** os trechos que ficaram falsos: o tutorial, a tabela de configuração, o que impede publicar, as receitas, os exemplos, o Perfil, a conferência da 215, a publicação da 149, a lacuna do papel da 211, os documentos da 115, a tabela dos e-mails, o que dizia que a convocação por publicação não manda mensagem, o catálogo de capacidades e a Maturidade.
- **As Novidades ganharam seis notas**, e a da página do convocado passou a citar o #721.
- **Pendente:** as leituras por pessoas da 214 e da 217, o leitor de tela e a conferência do e-mail num servidor real. Os números da Maturidade não foram recontados: as contagens de tabelas e migrations não incluem estes PRs.
- Rótulos e frases foram conferidos no código da `main`. As telas do produto não foram abertas nesta atualização.

# Atualização de 24/12/2026 da Visão do Sistema: a formalização (218 a 221), uma vaga por pessoa (223), os modelos e duas correções de tela (#729 a #734)

Descrita sobre a `main` em `c4061dfe`, depois dos sete merges do dia. Nenhum deles tem migration.

- **Formalização (#732), três seções novas** em `#formalizacao`: a tela do setor (`#tela-do-setor`, 218), o pacote (`#pacote-da-formalizacao`, 220) e o Requerimento para o setor (`#requerimento-no-setor`, 221). O selo das três é *Parcial*: nenhum setor real as usou.
- **Planilha de matrícula (#732)**, em `#planilha-so-com-aceitos`: só quem foi aceito (219). Corrigida a tabela que dizia que quem ainda não respondeu entrava, e o que recusa o download.
- **`#uma-vaga-por-pessoa` (#733)**, seção nova, com o que a 223 não resolve. A chamada feita fora do sistema e a apuração da cota passaram a apontar para ela.
- **`#modelos-do-gps` (#729)**: as versões novas dos seis e o que mudou no texto.
- **Conferência com o documento à vista (#734)**: o arquivo abre sem as miniaturas.
- **Corrigidos** os trechos que ficaram falsos: o manifesto do pacote, a frase de quem não tem designação, o que ficara fora do MVP da 117, a fase Conclusão com pessoas aptas, a contagem de tipos em PDF/A (dezessete, com a linha que faltava do comprovante da 208) e, na Maturidade, a consequência de aceitar antes do Requerimento, que a 211 já tinha tornado impossível.
- **O achado da dupla ocupação** ganhou a nota do que a 223 respondeu.
- **As Novidades ganharam cinco notas.** O #732 é uma nota só, porque um PR não pode estar em duas; a planilha entra nela como benefício. O #731, estudo com teste, e o #728, documentação, ficam sem nota.
- **Pendente:** as cinco propostas da 218; o formato do pacote e os campos do Requerimento com o Registro Acadêmico; a confirmação pela LGPD; as duas perguntas da 219; e a resposta da instituição sobre a lista em que a pessoa fica. Os números da Maturidade não foram recontados.
- Rótulos e frases foram conferidos no código da `main`. As telas do produto não foram abertas nesta atualização.

# Atualização de 25/12/2026 da Visão do Sistema: a marca do GPS (#736) e o diagnóstico do ambiente (222 e 224, #737)

Descrita sobre a `main` em `cdc7b181`, depois dos dois merges. O #737 tem três migrations.

- **Seção nova, `#diagnostico-do-ambiente`**, em *Segurança, auditoria e privacidade*: o veredito, a página (`#pagina-do-diagnostico`), o comando, o monitor externo e as rotinas (`#diagnostico-para-quem-implanta`). O selo é *Parcial*: nada rodou num servidor.
- **Seção nova, `#marca-do-gps`**, em *Entrar na gestão e navegar nela*: onde a marca está, onde não entra e o que espera a Comunicação do Ifes.
- **Tabelas:** a seção na barra, a permissão `ambiente:diagnosticar`, as rotas, a mensagem de teste entre os e-mails, `/diagnostico` entre os endereços fora da interface e o catálogo de capacidades.
- **Corrigidos** os trechos que diziam que o símbolo era marcador de lugar, que o portal mostrava só a sigla em tela estreita e que nenhuma unidade do systemd era versionada.
- **As Novidades ganharam duas notas.** A do diagnóstico aparece só a quem tem a permissão.
- **Pendente:** a revisão da dependência das capacidades, a lista de quem tem o papel em cada ambiente (a ampliação foi autorizada pelo usuário em 25/12), o ensaio em homologação e a decisão sobre o monitor seguir a mesma regra da página. Os números da Maturidade não foram recontados.
- Rótulos e frases foram conferidos no código. As telas do produto não foram abertas nesta atualização.

# Atualização de 26/12/2026 da Visão do Sistema: a força-tarefa de pendências (225)

Descrita sobre a branch da 225 (#740). As Novidades ganharam 13 notas. Nenhuma página nova: cada assunto foi corrigido onde já estava, com três subseções curtas para as specs 112, 212 e 213.

- **Cronograma (144)** e **Retificação (123)** deixaram de ser *Previsto*. A sequência de convocação publicada se corrige por Retificação (`#retificar-a-sequencia`), e o contrato de mutabilidade foi recontado no código: 178 campos.
- **Convocação:** a ciência do prazo no indeferimento (152), a prévia como o portal a mostra e o e-mail de que há resultado (156, `#aviso-do-desfecho`), **desligado em produção**.
- **Quem lê o que não foi publicado (112, `#leitura-do-nao-publicado`)**, nos papéis: a permissão `rascunho:ler`, o que a comissão e o Auditor ainda sabem, três linhas novas na matriz, e a Lista, a página do Processo, os anexos, a Retificação em curso e o papel Comunicação corrigidos.
- **Tornar sem efeito um não atendimento (212, `#revisao-do-nao-atendimento`)**: o ato, a vaga com mais pessoas do que lugar, a providência em Minhas atividades, o que a pessoa lê e qual chamada vale para o setor e a planilha (`#qual-chamada-vale`).
- **Lembrete do prazo e comprovante de recebimento (213, `#lembrete-da-convocacao`)**: as duas tabelas de e-mails, o aviso de pendência, a mensagem da convocação corrigida e o nome público que a implantação passou a exigir em `DJANGO_ALLOWED_HOSTS`.
- **A verificação da reserva é exigida desde o começo** (`#espera-pela-verificacao`), e a tabela dos modelos traz a versão 4 dos dois de ingresso com reserva.
- **Segurança:** as tabelas protegidas são 99. A figura e a legenda diziam 85 e 59.
- **Agenda da Etapa (179):** o aviso a quem avalia (`#aviso-a-quem-avalia`).
- **Revisão, corte, comissão, Centro, portal, diagnóstico e implantação:** o que cada um passou a fazer, nas seções deles.
- **Saíram das lacunas** as pendências resolvidas, inclusive a leitura do não publicado, o não atendimento sem conserto e a falta de lembrete ao convocado, a Retificação que invalidava a publicação das inscrições e a frase que chamava de previsto o *Quem faz o quê* (161).
- **Pendente:** a segunda entrega da 155, em que a comissão destina à ampla a vaga reservada sem ocupante, pronta na branch `claude/225-destinacao-da-vaga` e à espera de revisão; a decisão do usuário de ligar em produção o e-mail do resultado da convocação; as duas perguntas da 111 antes de atribuir o papel Comunicação (P-1 e P-7); e as validações com pessoas. Os números da Maturidade não foram recontados.
- Rótulos e frases foram conferidos no código. As telas do produto não foram abertas nesta atualização.

# Atualização de 26/12/2026 da Visão do Sistema: as decisões da força-tarefa (227)

Descrita sobre o #741. As Novidades ganharam quatro notas.

- **Sorteio:** o aviso da data da extração (`#aviso-da-data-da-extracao`), e o que a tela faz quando a Caixa não tem o concurso. A declaração do concurso não realizado foi construída e retirada; está em `claude/227-concurso-nao-realizado`.
- **Condução:** a presidência com o acesso suspenso não conta como quem conduz.
- **Agenda (179):** quem ficou sem entrevista é avisado uma vez.
- **Corte:** o rótulo "O corte espera resolver o empate"; saiu a lacuna de texto do anterior.
- **Modelos do GPS:** a versão nova dos três por sorteio, sem o dia da semana.
- As telas não foram abertas nesta atualização: foram vistas na verificação da 227.

# Atualização de 27/12/2026 da Visão do Sistema: a classificação que se explica (228 a 230, #749 a #751)

Descrita sobre a `main` em `9fe657e4`. Nenhum dos três PRs tem migration, permissão ou etapa nova.

- **Seção nova, `#por-que-nesta-posicao`**, entre a ficha do ato e o desempate, com três partes: o motivo na lista e no ato (`#explicar-a-ordem`), o que mudou durante a conferência (`#o-que-mudou-no-calculo`) e o percurso de uma pessoa (`#percurso-da-pessoa`).
- **Tabelas:** três capacidades no catálogo, a rota do percurso e uma pergunta nas frequentes.
- **Corrigidos** os trechos que ficaram falsos: a recusa quando o cálculo muda, que citava uma frase que a tela não mostra mais; a marca do critério gravada no ato, que é a do grupo e não a da pessoa; quem fica fora da faixa e segue por outra lista; os alertas e o desfecho do gesto do marco; e o nome do aviso da lista que ainda não pode ser classificada.
- **As três notas das Novidades** ganharam o "Saiba mais".
- **Pendente:** ninguém da comissão usou as telas (SC-6604 e SC-6801). Os números da Maturidade não foram recontados.
- Rótulos e frases foram conferidos no código da `main`.

# Atualização de 27/12/2026 da Visão do Sistema: a destinação da vaga (155)

Descrita sobre a branch do PR #752.

- **Vaga reservada sem ocupante (155)**, `#vaga-sem-ocupante` e `#reversao`: ao esgotar, a apuração não cede mais a vaga sozinha; a comissão a destina à ampla, com conferência, fundamento e desfazimento. O silêncio do Edital e a reversão pelo saldo seguem como antes. Corrigidos também o tutorial, a configuração, as prévias, a sequência de convocação, a página pública, o relatório, o catálogo e o glossário.
- **A trava depois da destinação:** se alguém volta à cota sem vaga para ele, só a apuração daquela cota espera; o quadro que encolheu para todas as listas do marco.
- **O que ainda segura a vaga:** o indeferimento que pode ser publicado e não foi, e a reavaliação que o recurso mandou fazer.
- **Pendente:** a condição da reversão pelo saldo (D-015 da 155), e em que lista fica quem aceitou por uma cota e virou titular da ampla.
- As telas do produto não foram abertas nesta atualização.

# Atualização de 27/12/2026 da Visão do Sistema: as correções das simulações dos modelos (#744 a #748)

Descrita sobre a `main` em `680edc43`. Nenhuma seção nova: cada mudança foi corrigida onde o assunto já estava. Nenhum dos cinco PRs tem migration.

- **Análise depois da classificação (#748)**, `#analise-por-leva`: o preliminar sai a cada leva e não há homologação. O texto dizia que a tela recusava os dois.
- **Cada Perfil espera o próprio corte (#748)**, `#cada-perfil-espera-o-corte`. O texto dizia que o Perfil sem corte emitido não era afetado. A tabela da prontidão ganhou essa espera.
- **Vaga reservada (#748)**, `#saida-da-lista-em-qualquer-etapa`: quem saiu da lista em qualquer Etapa não a ocupa, e ninguém é chamado por ela antes da verificação.
- **Vaga e chamada (#747)**, `#nenhuma-chamada-alem-das-vagas`.
- **Reclassificado (#744)**, `#reclassificado-por-ultimo`, com os dois limites que o PR registra.
- **Textos e caminhos (#745 e #746):** os documentos ditos na inscrição (`#documentos-ditos-na-inscricao`), o corte que não alimenta Etapa, o lugar sem pontuação no sorteio, a concorrência no e-mail, a ausência que só tira da reserva, a agenda lembrada antes e o definitivo de todas as listas.
- **As notas das Novidades** destes PRs ganharam o "Saiba mais".
- **Pendente:** os números da Maturidade não foram recontados, e os cenários de treinamento, que passaram a cortar antes de analisar, não foram relidos aqui.
- Rótulos e frases foram conferidos no código. As telas do produto não foram abertas nesta atualização.

# Atualização de 28/12/2026 da Visão do Sistema: a carta da convocação (231)

Descrita sobre a `main` em `9ba29460`, que já traz o PR #757. O PR não tem migration, permissão nem chave nova.

- **Seção nova, `#carta-da-convocacao`**, entre o aviso da convocação publicada e o lembrete: quem recebe a carta e quem continua com o texto de antes, a ressalva, quem assina, o painel verde da página e a leitura do e-mail na conferência.
- **Corrigidos** os trechos que ficaram falsos: o e-mail da convocação não levava nome nenhum, e agora leva o primeiro. O assunto da mensagem individual, no catálogo de e-mails, já estava desatualizado.
- **Também mudaram** a tabela das formas de comunicar, a conferência, a página da convocação e o catálogo de capacidades, com uma linha a mais.
- **A nota das Novidades** nasce com o "Saiba mais".
- **Pendente:** ler a carta no Gmail, no Outlook e num celular de verdade. Os números da Maturidade não foram recontados.
- Rótulos e frases foram conferidos no código da `main`.

# Atualização de 28/12/2026 da Visão do Sistema: a central de captação (232, 233 e 234)

Descrita sobre a `main` com os PRs #763, #764 e #765. São três migrations (`captacao/0001`, `captacao/0002` e `identidade/0009`), um papel e duas permissões novas. A central nasce desligada em produção.

- **Seção nova, `#central-de-captacao`**, em *Acompanhar e operar em escala*, depois da Visão Geral: as três telas, quem vê o quê, o convite por e-mail (`#convite-para-acompanhar`), o link da TV (`#link-da-tv`), o que ela não mostra e o que falta antes de ligar.
- **Corrigidos** os trechos que ficaram falsos: são onze papéis, e não dez, e a lacuna da Diretoria tem agora uma parte coberta pelo papel Captação.
- **Também mudaram** o menu da gestão, o cartão "Precisa fazer outra coisa?", os dois catálogos de e-mails, os dados pessoais, a trilha da unidade, as rotas, o catálogo de capacidades, o glossário e as pendências do encarregado de dados.
- **Três notas das Novidades**, com `requer_configuracao`: só aparecem onde a central está ligada. Com elas, os três PRs saíram do registro dos que não levam nota.
- **Pendente:** a resposta do encarregado de dados sobre os municípios, a origem dos dois sons, o teste das regras do nginx, uma televisão de verdade e caixas de e-mail reais. Os números da Maturidade não foram recontados.
- Rótulos e frases foram conferidos no código e nas capturas das specs. As telas não foram abertas nesta atualização.

# Atualização de 28/12/2026 da Visão do Sistema: a reavaliação que sai pior (018)

Descrita sobre a `main` em `4c2ac6ef`, que já traz o PR #756. O PR não tem migration.

- **Parágrafo novo, `#reavaliacao-que-sai-pior`**, junto da regra de que o recurso não piora a situação de quem recorreu: a consolidação encerra a reavaliação com o resultado mantido, e o caso que continua pendente.
- **Corrigidos** os trechos que ficaram falsos: a lacuna "Reavaliação que piora vira beco" saiu, e a tabela das decisões diz o que o candidato lê depois.
- **Duas notas das Novidades**, do #752 (a vaga de cota sem ninguém) e do #756.
- Rótulos e frases foram conferidos no código. As telas não foram abertas nesta atualização.

# Atualização de 29/12/2026 da Visão do Sistema: o Apoio ao atendimento e a recuperação de acesso (235 a 237)

Descrita sobre a `main` em `f10d48f3`, que traz os PRs #768 e #769, e com o texto da caixa cheia, que entra junto com esta atualização.

- **Seção nova, `#apoio-ao-atendimento`**, em *Acompanhar e operar em escala*, depois da central de captação: o que se procura e o que se vê, o que o GPS passou a registrar, quem vê e a recuperação de acesso (`#recuperacao-de-acesso`).
- **Corrigidos** os trechos que ficaram falsos: são doze papéis, e não onze; o aviso de mudança de acesso sai também quando o endereço entra pela confirmação do CPF; e a trilha da unidade mostra o nome de quem foi consultado no Apoio.
- **Também mudaram** o menu da gestão, os dois catálogos de e-mails, os dados pessoais, as rotas, o catálogo de capacidades, as perguntas frequentes e o glossário.
- **Duas notas das Novidades**, uma do #768 e outra do #769, só para quem tem a capacidade.
- **Pendente:** a validação institucional das provas, dos representantes, da guarda do requerimento, da regra do prazo e dos prazos do registro; e a medida, com duas pessoas da equipe, do tempo de pedir e aprovar. Os números da Maturidade não foram recontados.
- Rótulos e frases foram conferidos no código. As telas não foram abertas nesta atualização.

# Atualização de 29/12/2026 da Visão do Sistema: o rastro de todo e-mail (239)

Descrita sobre o PR #772. A única migration dá nome a três tipos de mensagem.

- **Trecho novo, `#rastro-de-todo-email`**, na seção do Apoio ao atendimento: o que se registra, a falta de conexão e onde está a matriz completa.
- **Também mudaram**, na mesma seção, o que se lê ao abrir uma mensagem e a página de alguém da equipe.
- **Uma nota das Novidades**, só para quem tem o Apoio.
- Rótulos conferidos no código e nas telas, com dados fictícios.

# Atualização de 29/12/2026 da Visão do Sistema: o contato do Edital (238)

Descrita na própria branch do PR #770, a pedido do usuário, e não depois do merge. O PR traz duas migrations (`processos/0009` e `processos/0010`, a do horário de atendimento) e retira a configuração `PORTAL_ATENDIMENTO`.

- **Seção nova, `#contato-do-edital`**, em *Processo, Edital e publicação*, antes da Autoridade Signatária e da Unidade: os campos, onde o contato aparece, como muda, o que acontece com o Edital já publicado e a quem vai a resposta a um e-mail.
- **Corrigidos** os trechos que ficaram falsos: o canal de atendimento da unidade era opcional e recaía no `PORTAL_ATENDIMENTO`; as versões de cinco modelos do GPS; as linhas do resumo do documento; e o número de verificações do diagnóstico, que são vinte e oito.
- **Também mudaram** a etapa Identificação, as seções de conteúdo, o alcance da Retificação, a página pública, o catálogo de e-mails (`#a-quem-se-responde`), o catálogo de capacidades e o glossário.
- **Uma nota das Novidades**, com o "Saiba mais".
- **Concluído em 29/12/2026, pelo usuário:** a resposta a um e-mail real da homologação saiu endereçada ao contato (SC-7407), e o texto dos cinco modelos foi aprovado. Os números da Maturidade não foram recontados.
- Rótulos e frases foram conferidos no código, e a criação do Processo e a página do Edital publicado, no navegador.

# Atualização de 29/12/2026 da Visão do Sistema: o requerimento assinado (240) e o prazo do e-mail sem conta (235)

Descrita sobre a `main` com os PRs #774 e #776. Uma migration, `identidade/0011`.

- **Mudou a recuperação de acesso** (`#recuperacao-de-acesso`): o requerimento se anexa ao pedido, quem aprova o abre, e ele fica no pedido terminado. Também a linha dos dados pessoais, a tabela das páginas e a lista do que a instituição precisa validar, de que saiu "onde" se guarda.
- **O registro de um e-mail que nunca entrou dura 60 dias**, e não 30, por decisão do usuário. O de um ano não mudou.
- **Uma nota das Novidades**, só para quem pede ou aprova a recuperação. O #774 não leva nota.
- Rótulos conferidos no código e nas telas, com dados fictícios.
