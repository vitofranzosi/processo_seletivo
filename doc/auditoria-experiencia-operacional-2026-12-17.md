# Auditoria de experiência do usuário, operação e orientação contextual no GPS

*17/12/2026, com complemento no mesmo dia (seção 11) · `main` em `bd81bfec` · banco isolado `ps_auditoria_ajuda`, com o `seed_demo` e os vinte
cenários de treinamento (rodada 1) · telas reais percorridas como presidência, avaliador, Publicador,
Gestor, Elaborador e Julgador · nada foi alterado no código do produto e nenhuma spec foi aberta.*

Quatro levantamentos no código (um por frente) foram cruzados com a navegação ao vivo. O que só foi
lido no código está marcado, e a seção 9 diz o que não foi verificado.

Marcas: **[obs]** visto na tela, com o texto literal; **[cód]** lido no código por levantamento
auxiliar, com arquivo e linha, e não conferido na tela; **[inf]** leitura minha.

Capturas em [`capturas/`](auditoria-experiencia-operacional-2026-12-17/capturas/) · wireframes em
[`wireframes.html`](auditoria-experiencia-operacional-2026-12-17/wireframes.html).

> **Estado em 18/12/2026.** Este documento é de 17/12, e o que segue descreve o GPS daquele dia. Desde então entraram na
> `main` a U1, as correções comprovadas (#637), a spec 196, Minhas atividades de todas as responsabilidades (#638 a #641),
> que é a MA-1 deste plano, e a Visão do Sistema e as Novidades com as duas (#642). A correção da instrução do recurso
> impedida (#643) está aberta. Os cenários de treinamento que faltam (CEN-1) estão em curso, numa sessão própria. O que
> mudou está descrito na [Visão do Sistema](../docs/visao-sistema/index.html), em *Minhas atividades*.

## 1. Veredito

**O GPS já conduz o que ele sabe que está pendente, para quem preside e para quem avalia. Ele ainda
não conduz (1) quem age por papel da unidade, (2) o que nasce de uma decisão de alguém, e não de um
estado do Edital, e (3) quem compõe e precisa ver como as peças vão se comportar juntas.**

O que funciona, e não deve ser reaberto:

- O Centro de Controle responde "onde estamos", "o que é seu", "o que espera e até quando" e "o que
  está com outro papel". **[obs]** SIM08: *"1 ação é sua, 1 está com outro papel e 2 aguardam prazo
  ou resposta."* (captura 03)
- A tela do ato devolve o passo seguinte. **[obs]** Depois de emitir a ordem no SIM04: *"Próximo
  nesta lista: publicar o resultado, com quem publica resultado."* (captura 12)
- Minhas atividades leva direto ao contexto: os links já carregam Edital, marco, lista e âncora.
  **[obs]**
- A agenda da Etapa é um bom padrão de tela que dispensa tutorial: passos numerados, capacidade
  calculada ao digitar, *"Salvar não publica nada."* (captura 19)

A ajuda também não parte do zero. A barra já tem um grupo **Ajuda** com "Novidades" (126 notas desde
15/09) e "Documentação do Sistema" (27 páginas, glossário, tutorial "Monte um processo seletivo"), e
as telas têm quatro pontos de ajuda sob demanda: "Como preencher estes campos", "Termos desta tela",
"Entenda o ato" e "Como ler o mapa". O que falta é a **entrada por tarefa** e a **ligação entre a
tela e o passo a passo** — e isso já está registrado como proposta para spec própria, com o nome
"Guia do GPS", na D-014 da `168`.

## 2. Frente A — composição do Edital

Nove passos, numa rota só: Identificação, Perfis de Vaga, Cronograma, Etapas de Avaliação,
Classificação, Inscrição, Anexos, Conteúdo, Revisão (capturas 06 a 09).

**Bem resolvido.** Cada forma de Etapa mostra só os campos que admite; o barema tem prévia viva; as
pendências aparecem no passo em que se resolvem e todas na Revisão, com "Ir para…"; a Revisão traduz
a configuração nas frases do documento; a simulação da classificação mostra o corte e os empates.

| # | Dificuldade | Sev. | Evidência | Caminho |
|---|---|---|---|---|
| A1 | Não existe "etapa de entrevista" nem "de heteroidentificação": existem seis ou sete escolhas genéricas. Quem elabora pensa no nome; o formulário pergunta pelas propriedades | alta | **[obs]** cartão da Etapa (captura 06); **[cód]** a verificação é decisão + restrita a Modalidades + deliberação + publicações próprias | interface (receitas, W7) e tutorial |
| A2 | "Convocação" tem três sentidos em três passos, e a regra de corte decide ao mesmo tempo quem vai à Etapa seguinte e se haverá chamada para vaga | alta | **[obs]** ajuda do marco: *"sem corte não há geração, sem geração não há faixa, e sem faixa não há convocação — este marco classificaria e não chamaria ninguém"*, dentro de um bloco recolhido (captura 08) | interface: rótulos qualificados |
| A3 | A relação Etapa → marco → corte → resultado → convocação não é desenhada; só existe em prosa e, por marco, no painel de simulação | alta | **[obs]** Revisão é lista de frases (captura 09); **[cód]** a sugestão D4 do estudo de 07/11 não foi implementada | interface (W6) |
| A4 | O próprio sistema declara uma relação que não confere | alta | **[obs]** *"O sistema não relaciona o Cronograma aos marcos: confira se há período de recurso para o resultado de cada marco"* (capturas 05 e 09) | interface |
| A5 | Caráter, Peso, alcance e efeito do desfecho não têm explicação visível; a ajuda da Etapa tem 8 entradas e não os cobre | alta | **[cód]** `_etapa.html`, `compor_etapas.html:32-73` | texto no bloco "Como preencher" |
| A6 | Ajuda desatualizada: "Avaliações por inscrição… o sistema ainda não publica essa regra" é falso desde a `165` para a Etapa com decisão | média | **[obs]** texto na tela (captura 07); **[cód]** `compor_etapas.html:55-58` | correção de texto |
| A7 | Dependências contra a ordem do assistente: o "Documento que comprova" do barema (passo 4) lista documentos do passo 6 | média | **[cód]** `_criterio_de_avaliacao.html:77-88` | interface |
| A8 | Cronograma é o único passo de coleção sem bloco de ajuda, e o cartão do Evento não diz quem o usa | média | **[cód]** `_evento.html` | interface |
| A9 | O PDF só se vê no passo 9, e não há prévia do que o candidato lerá no portal | média | **[cód]** `compor_revisao.html:113` | interface |
| A10 | A composição não menciona a agenda: quem compõe não sabe que o período do Evento delimita os horários | baixa | **[obs]** a agenda só aparece dentro de "Distribuir" (captura 18) | uma linha de orientação |

**Já decidido, e mantido:** ajuda visível continua proibida nos cartões (FR-428 da `030`); a agenda é
operacional, sem caixa "exige agendamento" no Edital (`167`, D-001); a `185` recusou taxonomia de
tipos de Evento.

## 3. Frente B — operação depois da publicação

### 3.1 O que o GPS faz, o que faz em parte e o que não faz

Papéis reais: Elaborador, Homologador, Publicador, Gestor, Julgador de recursos, Auditor, Exportador
de matrículas, Comunicação, Formalização. A presidência da comissão não é papel: é vínculo com o
Processo. Abaixo, "condução" é o Gestor ou a presidência. **[cód]**, salvo onde marcado.

| Procedimento | Estado | Quem | Como se chega |
|---|---|---|---|
| Ver as inscrições recebidas | implementado | Gestor | Centro › Administração e histórico **[obs]**. A presidência recebe 403 **[obs]** |
| Publicar relação, preliminar e homologação das inscrições | implementado | Publicador | mesmo cartão do Centro; nenhuma lista cobra |
| Cancelar uma inscrição | parcial | só a pessoa titular, no portal | a gestão só lê "Canceladas pela titular" |
| Distribuir, registrar ocorrência, consolidar a Etapa | implementado | condução | providência "Distribuir" do Centro ou de Minhas atividades **[obs]** |
| Avaliar (documentos, notas, barema, vídeo) | implementado | membro alocado | Minhas atividades **[obs]** |
| Agenda da Etapa e convocação para a Etapa | implementado | condução | só de dentro de "Distribuir" **[obs]**; vira providência depois de configurada |
| Verificação por vídeo, encaminhar à entrevista ao vivo | implementado, por chave | avaliador; condução | Mesa; Minhas atividades **[obs]** |
| Publicar o resultado de uma Etapa | implementado, tela crua | Publicador | providência do Centro, ou "Publicações das inscrições" |
| Classificar, definir o corte, distribuir as vagas | implementado | condução | Centro e Minhas atividades **[obs]** |
| Sorteio | implementado | condução | Centro e Minhas atividades **[obs]** |
| Publicar o resultado do marco | implementado | Publicador | só o Centro de cada Edital **[obs]** |
| Recursos: admitir, instruir, julgar | implementado | só o Julgador | faixa da lista de Processos **[obs]**, captura 20. A presidência recebe 403 **[obs]** |
| Retificar; mudar uma data do cronograma | implementado | Elaborador → Homologador → Publicador | Centro › Administração e histórico › "Retificar" **[obs]**. Não há ato próprio para a data |
| **Suspender e retomar inscrições ou o Edital** | **inexistente** | — | a auditoria de 16/12 registra: "o procedimento seguro: não existe" |
| Comunicado do Edital | implementado, desligado em produção | Elaborador escreve; Publicador publica | Centro › Administração e histórico **[obs]** |
| Convocar para as vagas; documentos; desfecho | implementado | condução; conferente alocado | Centro e Minhas atividades **[obs]** |
| Publicar as convocações | implementado | condução | Centro › Documentos publicados |
| Formalização: definir documentos, designar, exportar | implementado | condução define; setor designado exporta | só o Centro, fase Conclusão |
| Vaga acrescida; faixa seguinte; sequência e chamada externa | implementado | condução | só de dentro da tela de ocupação |
| Declarar vaga não preenchida | parcial | condução | ocupação; a destinação à ampla por ato próprio ficou fora |
| **Passagem entre cotas** | **inexistente** | — | spec `158` em rascunho, com perguntas abertas |
| Validade e prorrogação | implementado | condução | cabeçalho do Centro; Minhas atividades |
| Encerrar ou cancelar o Edital e o Processo | implementado | Gestor | fim da página, recolhido **[obs]** |
| Relatórios, kit de divulgação, avisos aos candidatos | implementado | condução; Comunicação; Publicador | Centro › Administração e histórico |

### 3.2 As oito perguntas do operador

| Pergunta | Onde o GPS responde | Onde não alcança |
|---|---|---|
| Em que situação está? | "Onde estamos" e o mapa de fases do Centro **[obs]** | Edital cancelado cai na página antiga, sem andamento **[cód]** |
| Algo depende de mim? | "O que fazer agora", no Edital **[obs]** | entre Editais, três listas parciais; Publicador e Gestor não têm a sua (seção 4) |
| O que faço agora? | "Sua próxima ação", com "Por que esta" **[obs]** | depois de distribuir ou consolidar não há "próximo": ele só existe nas telas do marco **[cód]** |
| Qual o prazo? | datas de espera, com a origem **[obs]**; Agenda; validade | não há prazo de quem age — recusado em estudo anterior, e mantido |
| Onde faço? | "Abrir a tela", com Edital, lista e âncora **[obs]** | agenda, consolidação, vaga acrescida e chamada externa só de dentro de outra tela |
| O que acontece depois? | "Entenda o ato"; conferência antes de confirmar **[obs]** | o retorno raramente diz quem age em seguida fora das telas do marco |
| Há impedimento? | providência "Impedida", com "Quem resolve" | em Minhas atividades, o impedido fica entre as esperas, sem link (seção 4) |
| Efeito sobre o candidato e a página pública? | prévias e confirmações **[obs]** | o Centro não tem link para a página pública da seleção **[cód]** |

### 3.3 Achados

- **B1 · alta · o que nasce de uma decisão não tem entrada por intenção.** Inscrições, Retificar,
  Comunicados, relatório, formalização e "Encerrar ou cancelar o Edital" ficam em "Administração e
  histórico", cerca de 2.000 px abaixo do topo. **[obs]** captura 11.
- **B2 · alta · mudar uma data não aparece com esse nome.** O caminho é "Retificar", e quem não pode
  lê *"Peça a alguém com a permissão de retificar que a proponha"* — uma permissão, e não um papel.
  **[obs]**
- **B3 · alta · suspender e retomar não existem**, e cancelar é final. É a condição que mantém os
  comunicados desligados em produção. Fica com a spec de suspensão, pendente do usuário.
- **B4 · alta · a tela de publicar o resultado da Etapa é a mais crua do percurso.** Sem trilha, sem
  volta ao Edital, sem "Entenda o ato", e a confirmação leva para fora da gestão, ao portal.
  **[cód]** `resultados_da_etapa.html` não declara a trilha; `resultados_da_etapa.py:45` redireciona
  para `portal:resultado-da-etapa`. Não reproduzido: nenhum cenário traz Etapa com publicação própria.
- **B5 · alta · o trabalho da Etapa mora fora do Edital.** A trilha de "Distribuir" é *Processos
  Seletivos › código › Alocação por Etapa › Etapa*, sem o Edital. **[obs]** captura 18. A tela não
  tem "Voltar ao Centro" nem "Próximo". **[cód]** Quem chega pela providência não volta por onde veio.
- **B6 · média · recursos têm porta única.** Para o Julgador funciona bem: a faixa da lista leva
  direto a "Decidir recursos (1)" (captura 20). Quem conduz lê "Quem julga recursos: decidir 1
  recurso" e recebe 403 ao abrir. **[obs]** Numa equipe de duas ou três pessoas, alguém precisa
  acumular o papel. A auditoria de 16/12 registra um operador que criou uma Etapa de "análise de
  recurso" por não conhecer o fluxo.
- **B7 · média · dois vocabulários para o mesmo ato.** O Centro diz "Classificar a lista" e "Definir
  até onde se chama"; Minhas atividades e as telas de destino dizem "Emitir a ordem", "Emitir o
  corte", "Situação deste recorte". **[obs]** capturas 01, 03 e 12. A ponte é só o "no GPS: …".
- **B8 · média · seis nomes parecidos** — "Avisos aos candidatos", "Comunicados do Edital",
  "comunicação" da convocação, "Publicação das convocações", "Publicações das inscrições" e
  "Resultados divulgados". Só aviso e comunicado têm a diferença escrita. **[cód]**
- **B9 · média · a agenda só se descobre abrindo "Distribuir".** No cenário do agendamento, nem o
  Centro nem Minhas atividades a citam antes de configurada. **[obs]** captura 18. É coerente com a
  decisão de a agenda ser opcional; o custo é de descoberta.
- **B10 · média · a Retificação abre dizendo "9 campos alterados" sem nada tocado, e o servidor
  responde "Nenhum campo foi alterado".** **[obs]** captura 16, SIM02; os nove são "Efeito do desfecho
  desfavorável", "Efeito do não comparecimento" e "Regra de deliberação" das três Etapas. Achado a
  registrar; a causa não foi investigada.
- **B11 · média · a lista de Processos diz "Nenhum ato… aguarda você agora" a quem tem 32 atos em
  Minhas atividades.** **[obs]** A frase seguinte aponta a outra página, mas a primeira leitura é
  "nada". O mesmo descompasso foi anotado na preparação do teste com a equipe, de 13/11.
- **B12 · baixa** — o endereço de "Minhas atividades" é `/minhas-etapas`; o link "página anterior
  deste Edital" continua no Centro depois do "por um ciclo". **[obs]**

**Já decidido, e mantido:** sem motor de fluxo, sem tarefa gravada, sem prazo inventado, sem contador
na barra, sem página inicial nova. **Pendentes do usuário**, que esta auditoria não reabre: a spec
`161`, a spec de suspensão, a `158` e a simplificação da Retificação de datas.

## 4. Frente C — Minhas atividades

**Como funciona. [cód]** `interface/atividades.py:513-580`. Quatro fontes: presidência por vínculo,
alocação à conferência, alocação à Etapa e CPF coincidente. Nada entra por papel da unidade — decisão
D-004 da `160`. É leitura pura: sem tarefa gravada, sem contador na barra, sem e-mail (salvo o de CPF
coincidente).

**A lacuna principal, reproduzida ao vivo. [obs]** Como presidência, emiti a ordem do SIM04. A tela
disse *"Próximo nesta lista: publicar o resultado, com quem publica resultado"*. Como Publicador:

- o Centro do SIM04 mostra *"Sua próxima ação · Publicar o resultado"* (captura 13);
- Minhas atividades mostra *"Nada depende de você agora no que esta página cobre."* (captura 14);
- a lista de Processos mostra *"Nenhum ato de Edital ou de Retificação, recurso ou avaliação aguarda
  você agora"*, e manda abrir "O que fazer agora" no detalhe de cada Edital (captura 04).

Com 22 Processos em andamento, quem publica só descobre abrindo Edital por Edital, ou sendo avisado
por fora. **[cód]** O teste `test_a_presidente_que_publica_nao_ve_publicar_o_resultado` fixa esse
comportamento também para quem acumula presidência e publicação.

### Matriz de cobertura (resumo)

MA = Minhas atividades · Faixa = "Ações disponíveis para você", na lista de Processos. **[cód]**

| Atividade | Papel | Prazo visível | Em MA? | Onde aparece |
|---|---|---|---|---|
| Elaborar e submeter; homologar; publicar Edital e Retificação | Elaborador, Homologador, Publicador | — | não | Faixa |
| Julgar recursos | Julgador | — | não | Faixa |
| Analisar CPF coincidente | presidência (Gestor, sem presidente) | "até" | sim, com e-mail | MA |
| Publicar relação e homologação das inscrições | Publicador | — | **não** | só ação do Edital; nenhuma derivação cobra |
| Distribuir, consolidar, cumprir reavaliação | presidência | — | sim | MA e Centro |
| Montar e publicar a agenda | presidência | — | sim, depois de configurada | MA e Centro |
| Avaliar | avaliador alocado | fim do período | sim | MA |
| Congelar, observar extração, sortear | presidência | data da extração | sim | MA e Centro |
| Emitir ordem, corte, apuração | presidência | — | sim | MA e Centro |
| **Publicar resultado (marco e Etapa)** | Publicador | fim do recurso | **não** | só o Centro de cada Edital |
| Avisar candidatos | Publicador, Gestor, presidência | — | não (opcional) | Centro |
| Registrar início e prorrogar a validade | presidência | término | sim | MA |
| Convocar, registrar não atendimento, conferir documentos, desfecho | presidência; alocado à conferência | — | sim | MA e Centro |
| **Definir documentos e designar para a formalização** | presidência; acessos | — | **não** | só o Centro |
| Exportar documentos dos aptos | setor designado | — | não | página "Formalização" |
| Comunicado, encerrar, cancelar, acrescentar vaga | vários | — | não (decisão, não tarefa) | ação do Edital |

Automáticos: detecção de CPF no envio, despacho de avisos, vencimento de prazos pelo relógio. O
vencimento da convocação **não** registra nada sozinho: vira a atividade "Registrar o não
atendimento".

### Achados

1. **Alta** — quem publica não tem lista entre Editais (acima).
2. **Alta** — o que está pendente com outro papel some: a presidência não vê em Minhas atividades
   que o Edital dela está parado no Publicador ou no Julgador. A `161` ("Quem faz o quê"), que
   cobriria isso por Edital, está especificada e sem implementação.
3. **Média-alta** — "Em espera" junta Aguarda e Impedido sob *"Ninguém precisa agir até a data"*.
   Para o impedido a frase é falsa, e a linha não leva à saída. **[cód]** `_atividade.html:12-17`.
4. **Média** — "até dd/mm" tem quatro origens na mesma lista, sem dizer qual. A data não ordena e
   nada marca o vencido.
5. **Média** — a nota "A formalização: em Formalização, na barra" aponta a tela do setor; definir e
   designar, que são da presidência, ficam noutro lugar. **[cód]** `atividades.py:59`.
6. **Média** — nada empurra: sem e-mail e sem contador, só se sabe do trabalho abrindo a página.
7. **Baixa-média** — são duas listas pessoais complementares (Faixa e MA), cada uma remetendo à
   outra por nota.

**Sobre a D-004.** Ela foi deliberada: cobertura parcial do papel da unidade "ensina a confiar numa
lista incompleta". O que a evidência acrescenta é que a lista incompleta já existe, e são duas.
Alternativas, para decisão do usuário: **(a)** Minhas atividades passa a cobrir os papéis da unidade
por inteiro (W1); **(b)** as duas listas continuam, e a página vazia diz quantos atos esperam a pessoa
na outra; **(c)** manter. Não proponho transformar em tarefa as ações opcionais (comunicado,
Retificação por iniciativa, encerrar): elas pertencem à entrada por intenção (W2).

## 5. Frente D — Central de Ajuda orientada a tarefas

**É pertinente e viável, como continuação do que existe.** A Documentação do Sistema é organizada por
conceito, abre fora da moldura da gestão, começa com um parágrafo de hashes de commit (captura 02) e
não tem ligação com as telas. O material mais próximo de um tutorial já existe fora do produto:
`doc/cenarios-de-treinamento/guia-da-equipe.md` (objetivo, quem faz, passos com rótulos, resultado
esperado) e os cartões de `doc/teste-com-a-equipe-2026-11-13/`.

**Arquitetura da informação (W3).** Item "Guia do GPS" no grupo Ajuda. Abre com busca e com "para o
seu papel"; depois, seis grupos pelo ciclo: Elaborar o Edital · Configurar a seleção · Inscrições ·
Avaliar e classificar · Publicar, corrigir e comunicar · Convocar e concluir. A Documentação continua
como "Entender o GPS", e cada tutorial aponta a seção dela que explica o porquê.

**Estrutura do tutorial (W4).** Sete blocos em vez dos dez sugeridos: Quando usar · Quem faz · Antes
de começar · Passo a passo · O que acontece depois (sempre com a linha do candidato e a da página
pública) · Se algo impedir · Relacionados. "Alternativas de configuração" só nos de composição.

**Ajuda contextual (W5).** Nenhum mecanismo novo: uma linha "Como fazer" no fim dos quatro blocos
recolhidos que já existem, e nas recusas que tenham tutorial. O tutorial abre sabendo de que Edital a
pessoa veio, para que "Abrir esta tela" funcione.

### Inventário priorizado de tutoriais

Frequência e risco são estimativa minha **[inf]**, a calibrar com a equipe. "Cenário" é onde o passo
a passo pode ser conferido.

| # | Tutorial | Quem | Freq. | Risco | Cenário | Por que entra |
|---|---|---|---|---|---|---|
| 1 | Publicar um resultado (preliminar e definitivo) | Publicador | alta | alto | C04, C08, C09 | ato sem volta, e hoje sem lista que o anuncie |
| 2 | Mudar uma data do cronograma | Elaborador → Homologador → Publicador | média | alto | C13 | não existe com esse nome na interface |
| 3 | Retificar um Edital publicado | os mesmos | média | alto | C13 | três papéis, o que se corrige e o que não |
| 4 | Distribuir, avaliar e consolidar uma Etapa | condução; avaliador | alta | médio | C05 | passa por três telas sem "próximo" |
| 5 | Classificar a lista e definir até onde se chama | condução | alta | alto | C04, C09 | dois vocabulários; o corte decide a convocação |
| 6 | Decidir um recurso | Julgador | média | alto | C08 | porta única; já houve quem improvisasse uma Etapa |
| 7 | Convocar, conferir documentos e registrar o desfecho | condução; conferente | alta | alto | C10 a C12 | o percurso mais longo da operação |
| 8 | Configurar uma entrevista e montar a agenda | Elaborador; condução | média | médio | C20 | composição e condução em momentos diferentes |
| 9 | Configurar a verificação da autodeclaração | Elaborador; condução | média | alto | C18, C19 | é combinação de cinco escolhas, sem nome na tela |
| 10 | Configurar a classificação: marco, corte e desempate | Elaborador | alta | alto | C01 | o passo mais denso da composição |
| 11 | Publicar a relação e a homologação das inscrições | Publicador | alta | médio | C03 | nenhuma lista cobra |
| 12 | Análise de títulos com barema | Elaborador; avaliador | média | médio | C01, C05 | documento que comprova vem de outro passo |
| 13 | Realizar um sorteio | condução | média | alto | C06, C07 | já tem guia em `doc/`; adaptar |
| 14 | Tratar inscrições com o mesmo CPF | condução | baixa | alto | — | já tem guia em `doc/`; adaptar |
| 15 | Definir os documentos e designar o setor da formalização | condução | média | médio | C16, C17 | só aparece no Centro |
| 16 | Registrar o início e prorrogar a validade | condução | baixa | alto | C09 | trava a convocação |
| 17 | Vaga que sobrou: faixa seguinte, vaga acrescida, não preenchida | condução | baixa | alto | C15 | só de dentro da ocupação |
| 18 | Começar um Edital: modelo, Edital anterior ou arquivo | Elaborador | média | baixo | C01 | três portas no passo 1 |
| 19 | Constituir a comissão e alocar por Etapa | Gestor; presidência | média | médio | C03 | pré-requisito que nada cobra |
| 20 | Avisar os candidatos por e-mail | Publicador; condução | alta | baixo | C09 | aviso, comunicado e publicação se confundem |
| 21 | Encerrar ou cancelar um Edital | Gestor | baixa | alto | C14 | final; cancelar não gera documento |
| 22 | Publicar um comunicado | Elaborador; Publicador | — | médio | — | entra com a liberação em produção, não antes |

**Sem tutorial, de propósito:** suspender e retomar (não existe; o tutorial nasce com a decisão da
spec de suspensão — escrever antes seria inventar o procedimento seguro que a auditoria de 16/12 diz
não haver), passagem entre cotas (não existe) e cancelar inscrição pela gestão (só a titular cancela).
Para esses, o Guia diz que o GPS não faz, e a quem levar o caso. Kit de divulgação, relatórios,
acessos, unidades e assistente ficam para depois: têm tela própria e baixo risco.

Os dez primeiros são a proposta para a primeira leva.

### Sustentabilidade e governança

O GPS mudou 126 vezes em três meses, pelo que as Novidades contam. Tutorial sem conferência envelhece
em semanas — foi o que aconteceu com o manual de 08/09 (31 capítulos planejados, só o piloto feito,
capturas vencidas pelo polish seguinte).

- **Formato:** um catálogo versionado no repositório, no molde de `novidades.toml` — sem dependência
  nova, revisado no PR, viajando com o código. Cada tutorial declara as telas (por nome de rota), os
  papéis, os rótulos que cita e o cenário de treinamento em que é conferido.
- **Guardiões baratos, em todo PR:** a rota existe; o papel existe; o rótulo citado aparece no
  template da tela; o cenário existe. Rótulo que muda quebra o teste e aponta o tutorial.
- **Guardião caro, só para os principais:** uma jornada no navegador percorre os passos e grava as
  capturas. A infraestrutura já existe (`Jornada.capturar`, cenários C01–C20).
- **Lista de dispensas com motivo**, como a `curadoria.toml` das Novidades: toda seção da barra e
  toda natureza de providência tem tutorial ou está em "sem tutorial, porque…".
- **Definição de concluído:** uma seção fixa no modelo de spec — "Operação e ajuda: cria atividade
  operacional? aparece em Minhas atividades ou em O que fazer agora? pede tutorial? pede nota?".
  Sozinha, é declarativa e apodrece; vale junto com a lista de dispensas, que é conferida.
- **Quem mantém:** quem entrega a funcionalidade atualiza o tutorial no mesmo PR; a curadoria do tom
  segue a das Novidades.

**Ressalva que vem de decisões anteriores.** A DEC-13 (15/10) recomendou adiar o manual até alguém
operar: "um manual escrito antes de alguém operar mede o sistema contra si mesmo". Ninguém de fora do
desenvolvimento foi observado usando o GPS. Vale para o Guia: os primeiros tutoriais deveriam sair de
uma sessão com a equipe, com os cartões de tarefa que já estão prontos.

## 6. Dois tutoriais de exemplo

Escritos sobre o que as telas mostraram em 17/12, com os rótulos reais.

### 6.1 Operação — Como mudar uma data do cronograma de um Edital publicado

**Quando usar.** A prova, o resultado ou o fim das inscrições vai acontecer noutro dia. Para só
informar, sem mudar a regra, use um comunicado.
**Quem faz.** Elaborador propõe; Homologador homologa; Publicador publica.
**Antes de começar.** O Edital está "Publicado" e a página dele diz "Nenhuma Retificação em curso".

1. Abra o Edital. Em "Seu papel aqui" deve estar "Você propõe Retificações."
2. Desça até **Administração e histórico** › **Ações e consultas do Edital** e escolha **Retificar**.
3. Leia "Como funciona": só o campo que você alterar muda; o resto permanece.
4. Em **Ir para**, escolha **Cronograma** e altere a data do Evento.
5. Preencha a **Justificativa**.
6. Use **Ver o que vai mudar** e confira a lista.
7. Envie para homologação. A partir daí o ato é do Homologador e, depois, do Publicador.

**O que acontece depois.** Para o candidato, nada muda até a publicação; publicada, a página pública
mostra a data nova e a Retificação entre os documentos. No GPS, as Etapas ligadas ao Evento passam a
usar a data nova, e a Agenda dos Editais avisa enquanto a Retificação não vigora.
**Se algo impedir.** "Nenhum campo foi alterado" — a Retificação precisa mudar algum conteúdo. "O que
não se corrige por Retificação nesta seção" lista o que fica de fora, com o motivo (número, ano,
prazos já concedidos).
**Atenção.** Hoje o rodapé pode mostrar "9 campos alterados" antes de você tocar em qualquer coisa
(achado B10): confie em "Ver o que vai mudar".
**Relacionados.** Retificar um Edital publicado · Publicar um comunicado.
*Passos 1 a 6 conferidos no SIM02; o passo 7 não foi executado nesta sessão.*

### 6.2 Composição e condução — Como configurar uma entrevista e montar a agenda

**Quando usar.** A seleção tem uma fase em que cada pessoa é atendida num dia e horário.
**Quem faz.** Elaborador configura a Etapa, antes da publicação; a presidência da comissão monta a
agenda, depois.

*Na composição (passo 4, Etapas de Avaliação):*

1. **Acrescentar Etapa** e dê o nome que o Edital vai publicar, como "Entrevista".
2. Em **Evento do Cronograma**, escolha um Evento com início **e** término: é esse período que
   delimitará a agenda. Se não existir, crie-o antes, no passo Cronograma.
3. Em **Como esta Etapa é concluída**, escolha **Com pontuação** (ou "Com decisão, sem nota", se a
   entrevista só aprova ou reprova).
4. Em **Caráter**, marque **Classificatória** (e "Eliminatória", com nota mínima, se for o caso).
5. Informe o **Peso** se a nota entra na classificação, e monte o **Barema** se a banca pontua por
   critério.
6. No passo **Classificação**, marque a Etapa em **Etapas que entram na ordem**.

*Na condução, com o Edital publicado e as inscrições encerradas:*

7. Como presidência, abra **Minhas atividades** e a linha **Distribuir N inscrições…** da Etapa.
8. No cartão **Agenda** ("Esta Etapa ainda não tem agenda"), escolha **Configurar a agenda**.
9. Preencha **Atendimento**, **Dias e horários** e **Bancas**. O quadro ao lado diz se cabem todos.
10. **Salvar e montar a agenda**. Salvar não publica nada; a publicação é o passo seguinte, com
    conferência.

**O que acontece depois.** Publicada a agenda, o candidato vê o horário na área dele e recebe um
aviso; a página pública mostra só o nome da banca. O endereço da sala virtual vai só para a pessoa.
**Se algo impedir.** Sem o endereço da sala, a agenda pode ser montada, mas não publicada.
*Passos 1 a 6 lidos no SIM01; 7 a 9 conferidos no SIM20; montagem e publicação não executadas.*

## 7. Wireframes

Em [`wireframes.html`](auditoria-experiencia-operacional-2026-12-17/wireframes.html): W1 Minhas
atividades com os papéis da unidade · W2 "Outras ações neste Edital" · W3 Guia do GPS · W4 página de
tutorial · W5 ajuda contextual · W6 mapa do certame na Revisão · W7 receitas de Etapa.

## 8. Roteiro incremental

**Substituído em 17/12 pelo roteiro revisado com as decisões do usuário**, em
[`plano-de-evolucao.md`](auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md). A
principal mudança: a composição do Edital vem antes do Guia, para que os tutoriais não descrevam
telas que vão mudar.

## 9. O que não foi verificado

- Não percorridos ao vivo: portal do candidato, sorteio, o registro de um desfecho de convocação e a
  largura de celular. Homologação, recurso, convocação, formalização e encerramento foram percorridos
  no complemento (seção 11).
- A publicação própria de resultado de Etapa não pôde ser reproduzida: **nenhum cenário de
  treinamento a traz** (C18 e C19 têm a verificação sem publicação própria). O que se afirma dela
  vem do código, conferido por mim: o template não declara trilha e a confirmação redireciona ao
  portal (`resultados_da_etapa.py:45`).
- O envio da Retificação, a montagem e a publicação da agenda não foram executados.
- Frequência e risco do inventário de tutoriais são estimativa.
- **Nenhuma pessoa da equipe foi observada.** Tudo aqui é leitura de tela por quem conhece o modelo.

## 10. Decisões do usuário

Tomadas em 17/12/2026, depois da leitura deste relatório, e registradas no
[plano de evolução](auditoria-experiencia-operacional-2026-12-17/plano-de-evolucao.md): Minhas
atividades passa a cobrir todas as responsabilidades (revisão da D-004 da `160`); o Guia do GPS é
especificado agora e implementado depois das interfaces estabilizadas; as correções viram um
incremento de UX operacional; receitas e mapa do certame são prototipados antes de implementar; o
critério "Operação e ajuda" entra no processo de desenvolvimento.

## 11. Complemento de 17/12 — os cenários que faltavam

Percorridos ao vivo no mesmo banco, depois das decisões. Todos os atos foram praticados em dados
fictícios dos cenários de treinamento.

**Homologação (C01). Funciona como canal.** Depois de a Elaboradora submeter, a faixa da lista do
Homologador mostra *"Homologar o Edital · Edital em revisão · desde 17/12/2026"* (captura 21), e a
confirmação diz o que vem depois: *"Depois deste ato, o Edital fica aguardando quem publica."*
Homologado o Edital, a faixa da Publicadora passa a mostrar *"Conferir e publicar o Edital"* — **e
não mostra "Publicar o resultado" do SIM04, que também é dela e já estava pendente.** É o achado
principal da frente C visto pelo outro lado: a mesma pessoa, a mesma lista, uma publicação sim e
outra não. **[obs]**

**Recurso (C08). O julgamento é cego, e ninguém é chamado a instruí-lo.** O Julgador chega bem pela
faixa (captura 20). Na peça, lê *"Para abrir o resultado atacado, a avaliação que o produziu e os
documentos da inscrição é preciso presidir este Processo […]. Julgar não as concede."* e *"Nada foi
instruído neste recurso. […] A instrução depende da permissão de gerir a comissão ou da presidência
deste Processo"* (captura 22). A instrução não aparece como atividade da presidência, nem em Minhas
atividades nem no Centro do SIM08. Registrada a decisão ("Deferir determinando reavaliação"), a tela
recarrega com "Julgado", **sem mensagem de confirmação e sem dizer quem age em seguida**. A
consequência chega certa à presidência: *"↺ Obsoleto · Cumprir 1 reavaliação determinada"*, em
Minhas atividades e no Centro, e "Publicar o resultado definitivo" passa a esperar com o motivo
certo. **[obs]**

**Convocação (C10 → C12). É o percurso mais bem conduzido do GPS.** O gesto "Convocar os titulares"
tem conferência, e o retorno diz o que aconteceu, o próximo passo e a volta ao Centro (captura 23).
Cada chamada traz "Próximo passo · Conferir os documentos"; a tela dos documentos diz "Pessoa 1 de
3" e "Próxima com documento a conferir", e só aceita "conforme" depois de abrir o arquivo (captura
24). O receio da frente C — de que a conferência não levasse ao documento — não se confirma: é um
clique. Dois pontos: o **vencimento do prazo é digitado à mão** (*"Deixe em branco se o Edital não
publica prazo"*), sem sugestão a partir do Edital; e a **autoridade signatária** é exigida só no fim
da conferência, descoberta pelo aviso do navegador. **[obs]** O registro do desfecho não foi
executado.

**Formalização (C16, C17). O setor tem o seu lugar; a presidência, não.** A pessoa designada vê
"Formalização" na barra e a lista dos Editais em que foi designada — sem dizer quantas pessoas
aguardam exportação; o detalhe é claro: *"Aceite em 17/12/2026 · Ainda não exportada"* e *"Verificar
e exportar todos os aptos (3)"* (captura 25). No SIM17, o Centro dá à presidência *"Sua Conclusão ·
Designar quem recebe os documentos — ninguém está designado"*, e Minhas atividades, filtrada no
mesmo Edital, mostra só a ordem a emitir. **[obs]**

**Encerramento (C14). Três frases que não combinam.** O Gestor abre o Centro e lê *"2 ações são
suas"* e *"Você conduz a seleção"* — e a Minhas atividades dele está vazia, porque a `160` tirou do
Gestor a condução: **o Centro e a lista pessoal discordam sobre o Gestor.** A tela de encerrar diz
*"Nenhuma pendência registrada no GPS impede o encerramento."* com as duas ações abertas, e *"O que
aparece acima como continuando segue possível"* sem nada acima (captura 26). Encerrado, o Centro
continua dizendo "2 ações são suas"; a página do Processo, com o único Edital encerrado, diz
*"Nenhuma ação sua no nível do Processo"* e não sugere encerrar o Processo. **[obs]**

**O contador da Retificação (B10) é defeito de formulário, e não de redação.** Causa **[cód +
obs]**: `_retificacao_linha.html:60` sempre acrescenta uma opção vazia com o rótulo padrão "Sem
restrição"; nos campos "Efeito do desfecho desfavorável", "Efeito do não comparecimento" e "Regra de
deliberação", a lista de opções **já traz** outra opção vazia ("Não declarado", "Não declarada").
Saem duas opções com o valor `""`, as duas marcadas; o navegador mostra a segunda, e
`retificacao.js:54-57`, que compara opção a opção com o valor declarado, conta as nove como
alteradas. **A consequência vai além do contador:** quem retifica pode escolher "Sem restrição"
acreditando tirar o efeito, e o servidor recebe o mesmo vazio que "Não declarado (na Etapa restrita
e eliminatória, lido como eliminação)". O envio não foi reproduzido; a severidade é alta porque o
campo é conteúdo normativo de um ato publicado.

**Lacunas de cobertura dos cenários de treinamento**, que valem como trabalho: publicação própria de
resultado de Etapa; ordem emitida e resultado ainda não publicado, com o Publicador pendente em mais
de um Edital; Processo sem presidência ativa; recurso a instruir; agenda publicada com avaliador;
Edital cancelado; convocação com prazo vencido.
