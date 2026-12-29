# Feature Specification: O Requerimento de Matrícula alinhado à norma

**Feature Branch**: `claude/matricula-legislacao-alinhamento-080a9d`

**Created**: 2026-12-29

**Status**: aprovada pelo usuário em 29/12/2026, com ajustes, e autorizada a implementar. O nome social saiu para a [243](../243-nome-social/spec.md)

**Input**: a avaliação do requerimento contra a legislação e as diretrizes do usuário, de 29/12/2026: "Diferencie a modalidade de atendimento da exigência de assinatura. Avalie a possibilidade de derivar essa exigência dos modelos institucionais de edital, sem aumentar a complexidade de configuração
para a comissão. Preserve as regras dos editais já publicados e não introduza obrigações retroativas."

**Depende de**: `029`, `115`, `131`, `189`, `211`, `217` e `221`, todas na `main`.

> **Faixa de identificadores.** Abre em **FR-14420** e **SC-7802**. O intervalo anterior era o do nome social, que ganhou faixa própria. Decisões de outras features são citadas pelo assunto. As fontes lidas estão em [research.md](research.md).

## Por que esta feature existe

O Requerimento foi desenhado em setembro, a partir do formulário em papel do Cefor. Confrontado com as normas, falha em quatro pontos:

| | Hoje | O que se leu |
|---|---|---|
| **Nascido fora do Brasil** | não consegue enviar: a UF de nascimento é obrigatória e só aceita as 27 | o Censo Escolar de 2026 só pede UF e município de quem nasceu no Brasil |
| **Renda** | soma da família | a Plataforma Nilo Peçanha pede a renda por pessoa, e os formulários de Cachoeiro, Colatina e Cariacica perguntam assim |
| **RG** | número, órgão e data obrigatórios | Lei 13.460/2017, art. 10-A, § 1º, na redação da Lei 14.534/2023: o CPF basta para identificar, e outro número não se exige para isso |
| **Menor de 18 anos** | envia sozinho, sem responsável | Código Civil, arts. 3º, 4º e 1.690; ROD da Graduação, art. 22, § 3º: o requerimento do menor é do responsável |

Os três primeiros são a **Entrega 1**. O menor é a **Entrega 2**.

### Palavras

**Responsável legal** é quem representa ou assiste o menor: pai, mãe, tutor ou guardião. **Requerimento assinado** é o PDF que o GPS gera, com a assinatura do responsável. **Edital que exige a assinatura** é o que publica o documento da FR-14456.

## Clarifications

### Session 2026-12-29

- **Do usuário:** menoridade detectada pela data; dados do responsável exigidos; assinatura no próprio Requerimento, sem autorização à parte; registro presencial obrigatório **quando a assinatura for exigida**, auditável e com o servidor; pendência que impede o aceite; emancipação só com prova e conferência
  humana; nenhuma obrigação retroativa; nenhuma pergunta nova à comissão; e o candidato sabe antes o que fazer, quem assina e até quando.
- Q: O que decide se a assinatura é exigida? → A: O Edital, por um Documento Exigido que o modelo traz. Ver D-004.
- Q: E como ela se entrega? → A: Pela forma de atender (`217`), que é outra pergunta. Ver D-004.
- Q: O adulto passa a assinar? → A: Não. O Edital 76/2026 dispensa a assinatura por escrito, e os demais digitais do Cefor pedem só a marcação da declaração.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Tomás nasceu em Lisboa (Priority: P1)

Tomás é convocado. Diz que é estrangeiro, escolhe Portugal e escreve a cidade. Não tem RG, e envia.

**Independent Test**: enviar três requerimentos, um de cada nacionalidade, sem RG.

1. **Given** quem nasceu no Brasil, **When** envia, **Then** município e UF de nascimento continuam obrigatórios.
2. **Given** a brasileira nascida no exterior, **When** envia, **Then** a UF não é pedida, **and** a planilha de matrícula sai com o código do Brasil.
3. **Given** o estrangeiro, **When** envia, **Then** o país da nacionalidade é pedido, e a UF não.

### User Story 2 — A renda por pessoa (Priority: P1)

Bianca mora com três pessoas, e a família soma dois salários mínimos. A tela manda dividir a soma pelas quatro. Ela marca "Até meio salário mínimo por pessoa", e a planilha leva essa faixa.

**Independent Test**: responder pelo caso de Bianca e conferir a faixa no dossiê e na planilha.

1. **Given** o campo, **When** a pessoa o lê, **Then** o rótulo diz "por pessoa", e a nota ensina a conta, contando crianças e quem não tem renda.
2. **Given** a planilha só com requerimentos novos, **When** é gerada, **Then** o aviso de que a coluna superestima a renda não aparece.

### User Story 3 — Caio tem 17 anos, e a matrícula é pelo GPS (Priority: P1)

O Edital exige a assinatura. A página da convocação já diz a Caio que o responsável vai precisar assinar. Ele informa os dados da mãe, envia, baixa o Requerimento, ela assina, e ele anexa o PDF. Marta confere e registra o aceite.

**Independent Test**: percorrer o caso até o aceite, tentando-o antes da assinatura conferida.

1. **Given** a data que indica 17 anos, **When** Caio tenta enviar sem responsável, **Then** é recusado, e a tela diz o que falta.
2. **Given** o Requerimento enviado, **When** ele abre a convocação, **Then** o requerimento assinado está entre os documentos, com o PDF para baixar, quem assina e o prazo.
3. **Given** a assinatura não conferida, **When** Marta tenta o aceite, **Then** é recusado, e a recusa nomeia o documento.
4. **Given** alguém de 18 anos ou mais no mesmo Edital, **When** percorre o mesmo caminho, **Then** não vê pergunta, documento nem aviso sobre responsável.

### User Story 4 — A mesma coisa no balcão (Priority: P1)

No Edital de Duda, os documentos se entregam pessoalmente, e a assinatura é exigida. O pai assina a folha no balcão, e quem recebe registra a assinatura.

**Independent Test**: enviar, tentar o aceite sem o registro, registrá-lo e aceitar.

1. **Given** a convocação, **When** Duda a abre, **Then** lê que o responsável precisa ir assinar ou mandar a folha assinada, **and** o portal não pede arquivo.
2. **Given** o recebimento, **When** ninguém marca a assinatura, **Then** os documentos ficam registrados e ela continua pendente.
3. **Given** a pendência, **When** se tenta o aceite, **Then** é recusado; registrada, passa, **and** a trilha diz quem registrou e quando.

### User Story 5 — O Edital que dispensa a assinatura (Priority: P1)

O Edital de Rui, de 16 anos, não exige a assinatura. Ele informa o responsável e envia. A comissão o aceita como aceita os outros.

**Independent Test**: publicar o mesmo Edital sem o documento da FR-14456 e percorrer até o aceite, nas duas formas de atender.

1. **Given** o Edital sem a exigência, **When** o menor envia, **Then** nenhum documento a mais é pedido, e o aceite não depende de assinatura.
2. **Given** um Edital publicado antes desta feature, **When** alguém é convocado por ele, **Then** nada muda no que se exige.

### User Story 6 — Nina é emancipada (Priority: P2)

Nina tem 17 anos e é casada. Declara que é emancipada, não informa responsável e apresenta a certidão no lugar da assinatura.

**Independent Test**: declarar emancipação e tentar o aceite sem a prova, com a prova recusada e com ela conferida.

1. **Given** 16 ou 17 anos, **When** a pessoa se declara emancipada, **Then** o responsável deixa de ser pedido, **and** o documento passa a ser a prova da emancipação.
2. **Given** a declaração sem prova conferida, **When** se tenta o aceite, **Then** é recusado.
3. **Given** menos de 16 anos, **When** se declara emancipação por envio montado à mão, **Then** é recusada.

### Edge Cases

- **EC-1 A pessoa faz 18 anos depois de enviar.** Vale a idade do dia do envio. Com a convocação em aberto, ela pode atualizar o Requerimento, e aí responde por si: o documento deixa de ser pedido.
- **EC-2 A pessoa faz 18 anos entre começar e enviar.** Vale o dia do envio, e o responsável já digitado não é gravado.
- **EC-3 O nascimento do cadastro e o do Requerimento divergem.** Se um dos dois indica menos de 18 anos, a regra do menor vale. Quem confere o documento de identidade vê a diferença.
- **EC-4 O Requerimento é atualizado depois de assinado.** A assinatura era do anterior. O documento volta a ser pedido, e a página diz por quê.
- **EC-5 A assinatura é recusada.** Quem confere escreve o motivo, a pessoa o lê e envia outra, até o prazo.
- **EC-6 O Requerimento é pedido na inscrição.** Os dados do responsável entram ali. A assinatura só se pede a quem for convocado.
- **EC-7 O prazo venceu com a assinatura pendente.** A pessoa respondeu, e o lote do não atendimento não a alcança (`211`). Não há aceite condicional: a comissão corrige a convocação, com prazo novo, ou indefere com o fundamento.
- **EC-8 O Edital diz "nada a fazer" na convocação.** Não pode exigir a assinatura: a publicação recusa a contradição, como já faz com qualquer documento (`FR-12013`).
- **EC-9 O menor concorre a uma pós-graduação.** Quem colou grau está emancipado pelo Código Civil. Declara, e o diploma é a prova.
- **EC-10 Emancipação declarada num Edital que não exige a assinatura.** Não há documento a pedir. O dossiê diz que ela foi declarada, e que a declaração não é prova.
- **EC-11 O menor não tem pai nem mãe que o represente.** Tutor e guardião estão entre os vínculos. A prova da tutela é documento do Edital, e não do GPS.
- **EC-12 Maior de idade representado por outra causa.** Fora desta feature: o GPS não pergunta sobre capacidade civil.

## Requirements *(mandatory)*

### A. Nascimento e nacionalidade

- **FR-14420**: A nacionalidade MUST ter três respostas: brasileira; brasileira, nascida no exterior ou naturalizada; e estrangeira.
- **FR-14421**: UF e município de nascimento MUST ser obrigatórios só para quem nasceu no Brasil. Aos demais, a UF MUST NOT ser gravada, e a cidade é facultativa.
- **FR-14422**: O estrangeiro MUST escolher o país da nacionalidade, numa lista fechada que inclui "apátrida". Aos demais, o país MUST NOT ser gravado.
- **FR-14423**: A planilha MUST emitir `BR` nas duas primeiras respostas. Na estrangeira, a coluna continua vazia e nominal (`FR-453` da `031`), e o relatório MUST dizer o país.

### B. Renda

- **FR-14430**: O Requerimento MUST perguntar a faixa da renda familiar **por pessoa**, nas mesmas sete opções. O rótulo MUST dizer "por pessoa", e a nota MUST ensinar a conta.
- **FR-14431**: O GPS MUST NOT pedir o valor da renda nem o número de pessoas da casa.
- **FR-14432**: A faixa declarada como soma da família MUST continuar legível como soma, e MUST NOT ser copiada para um Requerimento novo: a pessoa responde de novo.
- **FR-14433**: A planilha MUST levar a faixa por pessoa, e o aviso da `FR-452` da `031` MUST aparecer só quando o arquivo tiver alguém com a medida antiga.

### C. Documento de identidade

- **FR-14440**: Número, órgão emissor e data de expedição MUST ser facultativos. A nota MUST dizer que o CPF já identifica a pessoa e que, na carteira nova, o número é o do CPF.
- **FR-14441**: Preenchido só em parte, MUST ser aceito, e o que falta sai como não informado.

### D. Quem tem menos de 18 anos

- **FR-14450**: O GPS MUST calcular a menoridade pela data de nascimento, no dia do envio, em horário de Brasília. MUST NOT perguntar se a pessoa é menor. Entre a data do Requerimento e a do cadastro, MUST valer a que indicar menoridade.
- **FR-14451**: Do menor, em qualquer Edital, MUST ser obrigatórios o nome, o CPF, o vínculo e o telefone do responsável legal. O vínculo MUST ser escolhido entre mãe, pai, tutor ou tutora, e guardião ou guardiã. Do maior, nada disso MUST ser gravado.
- **FR-14452**: Um responsável basta. O GPS MUST NOT pedir os dois pais.
- **FR-14453**: O PDF do Requerimento do menor MUST trazer os dados do responsável. Onde o Edital exige a assinatura, o que se baixa para assinar MUST trazer também a declaração aceita, o dia do aceite e o campo de assinatura. MUST ser o mesmo documento da `221`, com esses acréscimos, e MUST NOT haver autorização à parte. O do maior MUST continuar sem campo de assinatura.
- **FR-14454**: Onde o Edital exige, o estudante convocado e quem confere MUST poder baixá-lo depois do envio. O PDF MUST dizer a que envio corresponde, para que se perceba a assinatura de uma versão superada.

### E. A exigência da assinatura

- **FR-14456**: A assinatura MUST ser exigida só pelo Edital cuja versão publicada, a que a convocação citou, traz o Documento Exigido com a finalidade *requerimento assinado pelo responsável legal*. MUST NOT ser deduzida da forma de atender, do nome do documento nem do texto.
- **FR-14457**: Essa finalidade MUST vir do modelo de edital e acompanhar o documento em toda gravação, cópia e publicação. A elaboração MUST mostrá-la, MUST NOT perguntar por ela e MUST NOT perdê-la ao gravar. Retirar o documento MUST ser o que dispensa a assinatura.
- **FR-14458**: O documento MUST ser obrigatório, pedido na convocação e com a condição publicada, e o Edital MUST pedir o Requerimento de Matrícula. Fora disso, a publicação MUST ser recusada, dizendo o que falta.
- **FR-14459**: Nenhum Edital publicado MUST passar a exigir a assinatura por causa desta feature.

### F. O documento, para cada pessoa

- **FR-14460**: Quem responde pela condição MUST ser o GPS, e não a comissão. Para o menor, o documento MUST ser obrigatório e MUST NOT admitir "não se aplica". Para o maior, MUST NOT aparecer no portal, na conferência, nas contagens nem no bloqueio. Antes de o Requerimento ser enviado, MUST valer a data do cadastro.
- **FR-14461**: Quando o portal recebe os documentos, o do menor MUST ter o envio, a conferência, a pendência com motivo, a correção e o prazo dos demais (`115`), com o PDF para baixar junto. Sem Requerimento enviado, o envio dele MUST ser recusado, dizendo por quê.
- **FR-14462**: Quando se atende pessoalmente ou por outro canal, o portal MUST NOT pedir o arquivo, e MUST dizer quem precisa assinar, onde e até quando. Quem recebe MUST registrar a assinatura num gesto explícito, com autor, instante e trilha. Sem marcação, MUST continuar pendente.
- **FR-14463**: O aceite e a regularização MUST ser recusados enquanto o documento não estiver conforme, em qualquer forma de atender. É a única exceção à `FR-12053` e à `FR-12061` da `217`. MUST NOT existir aceite condicional nem ciência que dispense.
- **FR-14464**: Enviado um Requerimento mais novo que o assinado, o documento MUST voltar a ser pedido, e a página MUST dizer por quê.
- **FR-14465**: O GPS MUST NOT validar a assinatura nem dizer que é válida. A página de quem confere MUST mostrar o nome, o CPF e o vínculo do responsável declarado, para comparar.
- **FR-14466**: O setor que formaliza MUST poder receber o documento como qualquer outro da convocação, quando a presidência o incluir.

### G. Emancipação

- **FR-14470**: Quem tem 16 ou 17 anos MUST poder declarar que é emancipado. O responsável deixa de ser pedido. Abaixo de 16 anos, a declaração MUST ser recusada.
- **FR-14471**: Quando o Edital exige a assinatura, a prova da emancipação MUST ocupar o lugar dela, com as mesmas regras da FR-14461 à FR-14465. A declaração, sozinha, MUST NOT liberar o aceite.
- **FR-14472**: A tela MUST dizer que provas servem: escritura pública ou sentença, certidão de casamento, posse em emprego público efetivo, diploma de curso superior, ou emprego e negócio que deem economia própria. Quem decide se serve é quem confere.
- **FR-14473**: O dossiê e o PDF MUST dizer que a emancipação foi declarada e que a declaração não é prova.

### H. Saber antes

- **FR-14480**: O menor MUST saber, antes de começar o Requerimento, que o responsável será informado e, se o Edital exigir, que ele vai precisar assinar, como e até quando.
- **FR-14481**: Antes de publicado o prazo, a página da seleção e o documento do Edital MUST mostrar o documento com a condição dele, como mostram os demais.
- **FR-14482**: A comissão MUST ver, na convocação, a assinatura pendente, de quem é a vez e o que falta.

### Key Entities

- **Requerimento de Matrícula** (`029`): ganha o país, a renda por pessoa, os dados do responsável e a declaração de emancipação. O enviado continua imutável.
- **Documento Exigido** (`115`, `131`): ganha um valor na finalidade estruturada que ele já tem.
- **Lista da convocação** (`115`): sem campo novo. O que o item é para cada pessoa se lê do Requerimento.

## Success Criteria *(mandatory)*

- **SC-7802**: Uma pessoa de cada nacionalidade envia o Requerimento, sem RG e sem declarar nada falso.
- **SC-7803**: No caso da família de quatro pessoas com dois salários mínimos, o dossiê e a planilha dizem até meio salário mínimo, por pessoa.
- **SC-7804**: Para o adulto nascido no Brasil, os campos obrigatórios caem de 16 para 13.
- **SC-7805**: Onde a assinatura é exigida, nenhum menor chega ao aceite sem ela, ou sem a prova da emancipação, conferida: pela tela, em lote ou por envio montado à mão, em cada forma de atender.
- **SC-7806**: Onde não é exigida, o caminho do menor até o aceite tem os mesmos atos do adulto.
- **SC-7807**: A comissão publica um Edital vindo de modelo com a exigência sem responder a nenhuma pergunta nova.
- **SC-7808**: Três pessoas que nunca viram a tela marcam a faixa certa de renda num caso dado, sem ajuda. *(Humana.)*

## Decisões

### D-001 — A renda passa a ser por pessoa

Revê a decisão de 16/09/2026, que manteve a soma da família porque era o que o formulário do Cefor perguntava. A `031` mediu o efeito: a planilha põe a família três faixas acima. Rejeitado: pedir a soma e o número de pessoas e deixar o GPS dividir, que guardaria mais dados para chegar à mesma faixa.

### D-002 — A renda antiga fica onde está

A medida nova ganha campo próprio. Reaproveitar o antigo faria um Requerimento enviado dizer outra coisa da que a pessoa declarou.

### D-003 — Só o responsável assina

Aos 16 e 17 anos o menor é assistido: manifesta a própria vontade, e o responsável o acompanha. A manifestação dele é o aceite no GPS, com dia e hora, que o PDF traz. A do responsável é a assinatura. É também o que pedem os formulários de Cachoeiro, Vila Velha e Cariacica.

### D-004 — Exigir a assinatura e entregá-la são duas perguntas

O Edital 76/2026 é digital e dispensa a assinatura; Cariacica é on-line e a exige. **Exigir** é do Edital, e se diz com um Documento Exigido, que já tem condição publicada, conferência, pendência e bloqueio. **Entregar** é da forma de atender. O GPS reconhece o documento pela finalidade estruturada, que
vem do modelo e que a elaboração mostra sem perguntar. Assim a dispensa é a ausência, o publicado não muda, e a comissão não responde nada. Rejeitados: uma pergunta nova no Edital; e deduzir da forma de atender, que era a proposta anterior desta spec.

### D-005 — O bloqueio fica no aceite

É o ponto em que o GPS conclui algo sobre a convocação. O ROD da Graduação, art. 22, § 6º, veda o requerimento condicional, e por isso não há aceite à espera da assinatura. Rejeitado: aceitar antes e cobrar no setor da formalização, que só lê.

### D-006 — Nenhum modelo muda agora

Os seis modelos do GPS **não pedem hoje o Requerimento de Matrícula**. Para um deles exigir a assinatura, precisa de versão nova que peça também o Requerimento, e isso é regra do certame: depende do Cefor. A capacidade fica pronta e provada, e se liga lançando a versão.

## O que muda em outras specs, na implementação

| Onde | O quê |
|---|---|
| `029`, `FR-381` | Entram país, responsável e emancipação; RG e nascimento mudam de obrigatoriedade |
| `029`, `FR-412` | A faixa mede a renda por pessoa |
| `031`, `FR-452` e `FR-453` | Conforme a FR-14433 e a FR-14423 |
| `115` e `131` | A condição deste documento é respondida pelo GPS |
| `217`, `FR-12053`, `FR-12061` e `FR-12062` | A exceção da FR-14463, e o registro da assinatura também em *Por outro canal* |
| `221`, `FR-12320` | O PDF do menor traz o responsável e o campo de assinatura |

## O que fica de fora

- **Nome social:** é a `243`.
- **Dados do Censo Escolar que a secretaria pode colher depois:** zona e localização da residência, povo indígena e tipo de deficiência.
- **Os códigos da planilha**, que recusa a turma com alguém convocado por PcD ou quilombola: defeito próprio, a tratar à parte.
- **O alcance da Portaria MEC 796/2026** sobre vagas remanescentes: é da reserva de vagas.
- **CPF e identidade do responsável**, que Cariacica e Vila Velha pedem: o Edital já pode pedi-los como documento.
- **Procuração, validação de assinatura por programa e contato com o responsável.**

## O que depende da instituição, antes da produção

- **Cefor:** em que Editais exigir a assinatura, e se aprova a versão do modelo que a traz.
- **Registro Acadêmico:** se lhe basta a assinatura do responsável com o aceite do estudante no GPS.
- **Procuradoria:** se o CPF dispensa os dados do RG; que assinatura eletrônica serve ao responsável (Lei 14.063/2020, art. 5º); se um dos pais basta; e que provas de emancipação aceitar.

## Avaliação de LGPD *(exigida pela Constituição, princípio III)*

- **Dados novos:** país da nacionalidade; nome, CPF, vínculo e telefone do responsável; declaração e prova de emancipação. **Deixam de ser exigidos:** os três do RG.
- **Finalidade:** registrar a nacionalidade e dar validade ao ato do menor.
- **Terceiro:** o responsável é titular dos dados dele. Vão só a quem confere e a quem formaliza, e a tela diz para que servem.
- **Adolescente:** o tratamento se faz no melhor interesse dele, e nada se pede além do que o ato exige.
- **Trilha:** nenhum desses dados vai a ela. **Retenção:** a do Requerimento e a dos documentos da convocação.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Sim, onde o Edital exigir: conferir a assinatura do responsável, ou a prova da emancipação; no presencial, registrá-la.
2. **Gera pendência para Minhas atividades?** Não uma nova. O documento entra na conferência da convocação, que já tem linha na matriz de cobertura.
3. **Altera um fluxo existente?** Sim: o Requerimento ganha campos, e o recebimento presencial, uma marcação.
4. **Muda tutorial ou ajuda contextual?** Sim: a Visão do Sistema, onde fala do Requerimento.
5. **Pede procedimento novo?** Sim: conferir a assinatura do gov.br no validador do ITI, já descrito na `237`, e o que serve de prova de emancipação.

## Assumptions

- O GPS não está em produção, e não há acervo a converter. As regras para respostas antigas servem à homologação e à imutabilidade do que foi enviado.
- Os cursos do Cefor exigem ensino médio completo ou graduação: menores serão poucos, em geral de 17 anos.
- A data de nascimento é declarada. Quem confere o documento de identidade é quem percebe a errada.
