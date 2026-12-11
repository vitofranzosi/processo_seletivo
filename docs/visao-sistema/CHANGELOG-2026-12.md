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
