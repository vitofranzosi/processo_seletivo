# Estudo: uma inscrição guiada por perguntas ajudaria o candidato a achar a reserva que serve para ele?

*01/01/2027, sobre a `main` em `de8b6efa6`. Só estudo e protótipos: nenhuma linha do produto mudou.*

> **Decisão do usuário, em 01/01/2027, depois deste estudo**
>
> 1. **As perguntas não serão construídas agora.** Não há previsão de o GPS conduzir, no início, editais técnicos com oito reservas. O estudo fica como referência para o futuro.
> 2. **Dois gatilhos para retomar**, e basta um: editais com várias condições de elegibilidade combinadas; ou sinais de que os candidatos continuam com dificuldade mesmo depois de simplificada a escolha da modalidade.
> 3. **A ampla continua marcada por enquanto.** Deixar de marcá-la é decisão separada e está em aberto. A DP-14 e o banco não mudam.
>
> **Próximo passo:** as explicações de cada modalidade, em cartões, seguem como entrega própria, depois dos problemas apontados na auditoria da inscrição (PR #856). A dissertação lembrada foi identificada pelo usuário no mesmo dia, e a seção 4 foi corrigida com ela.
>
> **Ponto de partida, se as perguntas forem retomadas:** o trabalho de Jeane de Almeida Alves (Ifes, 2020), indicado pelo usuário como possível base. Antes de usar, é preciso ler a dissertação e atualizar o quadro do e-book: o limite de renda mudou de 1,5 para 1 salário mínimo, falta a reserva para quilombolas e uma das siglas está trocada (seção 4).
>
> O texto abaixo é o do estudo, como foi escrito antes da decisão. Só a seção 4 e as referências a ela mudaram depois.

## 1. Resposta

**Perguntas, ainda não. Explicar cada opção e parar de marcar a ampla, sim.**

- **A hipótese está certa.** Quando o edital declara só as cotas, a tela já vem com "Ampla concorrência" marcada, e a pessoa chega à revisão sem ter escolhido. Dos seis modelos do GPS, um cai nesse caso: ingresso por sorteio com reserva.
- **A tela não explica nada.** Ela mostra o nome da modalidade e mais nada. O GPS tem um campo de descrição, mas a composição não o oferece e o portal não o mostra.
- **Escolher a reserva não tira a pessoa da ampla.** É assim nos editais do Ifes que li e no cálculo do GPS. A tela não diz isso, e é a informação que mais pode mudar a escolha.
- **Nos editais que o Cefor conduz hoje, perguntas acrescentam pouco.** Com duas reservas, a pergunta seria "você é pessoa com deficiência?", e o nome da opção já diz isso.
- **Perguntas passam a valer a pena quando as condições se combinam**, como escola pública, renda e cor. São as oito reservas dos cursos técnicos do Ifes, que não estão entre os modelos do GPS.

**Recomendação:** fazer a alternativa mínima (seção 6) e guardar as perguntas para quando um edital com condições combinadas for entrar no GPS.

**Ela reabre uma decisão sua.** Em 27/09/2026, na DP-14, você decidiu que a ampla viria marcada, porque exigir a escolha pediria um campo novo no banco. O motivo técnico continua valendo.

Protótipos: [abrir](estudo-inscricao-guiada-2027-01-01/index.html) · [capturas](estudo-inscricao-guiada-2027-01-01/capturas/)

## 2. Como o GPS trata isso hoje

Conferi no código e na tela, com dois editais fictícios publicados num banco de teste.

| Configuração do edital | O que a pessoa vê | Precisa escolher? |
|---|---|---|
| Só as cotas declaradas, com vaga na linha geral | Lista com **"Ampla concorrência" já marcada** | **Não** |
| A ampla declarada ao lado das cotas | "Selecione a modalidade" | Sim |
| Duas ou mais cotas, sem vaga na linha geral | "Selecione a modalidade", sem a ampla | Sim |
| Uma cota só, sem vaga na linha geral | A cota, informada como única | Não há escolha |
| Nenhuma modalidade | Nada | Não há escolha |

As duas primeiras linhas eu vi na tela ([pré-marcada](estudo-inscricao-guiada-2027-01-01/capturas/tela-real-so-cotas.png), [obrigatória](estudo-inscricao-guiada-2027-01-01/capturas/tela-real-ampla-declarada.png)). As outras três, li no código e nos testes.

**Por que vem marcada:** no banco, "escolheu a ampla" e "ainda não escolheu" são o mesmo valor vazio ([rascunho.py](../backend/processo_seletivo/inscricoes/application/rascunho.py#L489), [DP-14](decisoes-pendentes-da-consolidacao.md)). Por isso também não dá para contar quantas pessoas passaram sem olhar.

| Assunto | Estruturado no GPS | Só no texto do edital |
|---|---|---|
| Modalidade | código, nome, percentual, fundamento, vagas | **quem pode concorrer** |
| Descrição da modalidade | o campo existe e se retifica; está vazio nos seis modelos | — |
| Documentos | quais são pedidos em cada modalidade | por que são pedidos, e as alternativas aceitas |
| Grupos de prioridade (`204`) | nome, definição e ordem; **a tela mostra a definição** | — |
| Renda | faixa por pessoa, só no Requerimento de Matrícula | limite da reserva e como calcular |
| Cor ou raça | resposta no Requerimento de Matrícula | critérios e verificação |
| Deficiência, quilombola, escola pública | — | tudo |
| Concorrer também à ampla | o cálculo sempre faz: a ampla reúne todos os inscritos ([calculo.py](../backend/processo_seletivo/classificacao/application/calculo.py#L37)) | a regra, que a tela não repete |

O melhor precedente está na própria tela: os grupos de prioridade já aparecem em cartões, com a definição à vista e nenhum marcado. A modalidade ficou no seletor antigo.

## 3. O que dizem os editais

| Edital | Reservas | Cotista concorre também à ampla? | Quantas pode escolher |
|---|---|---|---|
| Ifes 72/2025 e 46/2026, técnicos | 8 combinadas | Sim, primeiro na ampla (72/2025, p. 4 e 6) | uma |
| Ifes 28, 35 e 57/2026, pós e aperfeiçoamento | PPI e PcD | Sim, ao mesmo tempo (35/2026, 4.3.1; 57/2026, p. 11) | uma |
| Ifes 90/2026, tutores | PPIQ, PcD, pessoa trans e travesti | Sim (7.7) | uma |
| IFF 33/2026, técnicos | 8 combinadas | Sim (numeração do edital, p. 42) | **várias, definidas pelo sistema** |
| IFPE 2026, versão em linguagem simples | combinadas | não localizei no guia | não localizei |
| Ifes 58, 59, 69, 72 e 77/2026 | nenhuma | — | — |

**O edital diz mesmo que o cotista concorre primeiro pela ampla.** Está no 72/2025 e na Lei 12.711/2012, art. 4º, § 2º, para os cursos técnicos. Na pós e no aperfeiçoamento, a regra vem da norma do Ifes que os editais citam.

**O quadro da página 7 do 72/2025 é um bom começo, com três limites.** Comparei o desenho com a lista de requisitos da página 6 ([conferir-regras.js](estudo-inscricao-guiada-2027-01-01/conferir-regras.js)):

- Ele dá **uma** resposta. Pelos requisitos, 11 dos 12 perfis possíveis com escola pública atendem a mais de uma reserva.
- Quem é pessoa com deficiência não chega à pergunta sobre cor. Uma pessoa preta com deficiência só vê a opção PCD.
- Ele não diz que o cotista concorre também à ampla.

**O IFF já faz perguntas na inscrição**, e o sistema dele inscreve a pessoa nas cotas em que ela se enquadra (edital 33/2026, item 2.2.1). É o enquadramento automático que você não quer. Serve como prova de que as perguntas são viáveis.

**Escolher a reserva também tem custo.** Há documentos a mais e, para pessoas pretas e pardas, a entrevista de verificação. No 57/2026, faltar a ela deixa a pessoa só na ampla pelo item 8.10 e a elimina pelo 8.11. Os dois itens se contradizem, e uma orientação honesta depende de a instituição resolver isso.

## 4. O que dizem as pesquisas

**A dissertação lembrada é a de Carlos Henrique Morellato**, *A comunicação como potencializadora do acesso de pessoas com autismo nos cursos de nível médio do Instituto Federal do Espírito Santo* (mestrado, UFBA, 2025), sobre os processos seletivos do próprio Ifes. Li a seleção dos participantes, no método, e o capítulo de resultados.

Os estudos falam de três coisas diferentes:

| Fenômeno | O que encontrei | Força |
|---|---|---|
| **Podia ter direito e não usou** | Números do Ifes que indicam o problema, e relatos de estudantes. Nenhum mede quantos tinham mesmo direito | média |
| **Escolheu a reserva errada ou não comprovou** | Medido em três institutos, inclusive no Ifes | forte |
| **Cotista que entrou pela ampla** | É a regra funcionando, e não perda de direito | — |

**Podia ter direito e não usou**
- **Ifes, pessoas com autismo, 2020 a 2024** (Morellato, 2025):
  - Dos 212 estudantes com autismo acompanhados pelo Ifes, 101 não entraram pela reserva para pessoas com deficiência. Em 2023 e 2024, eles foram a maioria: 81 contra 61 (gráfico 7, p. 125).
  - Foram 2.454 vagas reservadas para pessoas com deficiência e 848 inscritos nelas (p. 124).
  - Dos dez estudantes entrevistados, três não sabiam que a reserva existia. Outra a achou complicada, e outra teve medo de não conseguir entrar nem se adaptar (p. 138).
  - Oito dos dez tiveram ajuda da família para se inscrever (p. 137).
- **O que esses números não provam.** Não dá para dizer que os 101 tinham direito à reserva. A reserva também exige escola pública, e a análise não separa quem cumpria isso. O texto também fala em estudantes identificados como autistas só depois de entrar (p. 105). O autor escreve que o dado *sugere* uma barreira, e avisa que dez entrevistas ilustram, mas não generalizam (p. 125 e 129).
- **Ifes São Mateus, Engenharia Mecânica** ([capítulo](https://atenaeditora.com.br/catalogo/download-file/4619), p. 20 do PDF). De 2010 a 2012, todos entraram pela ampla, apesar da reserva. Os autores não perguntaram o motivo. O texto diz: "É possível inferir que a falta de inscrição nas vagas reservadas possa ter ocorrido" por desconhecimento, ou porque as pessoas acharam que disputariam menos vagas. É inferência, e não medida.
- O capítulo se apoia na tese de Dyane Brito Reis Santos (UFBA, 2009). Fui ao texto ([registro na UFBA](https://repositorio.ufba.br/handle/ri/11778)), p. 110: ela diz que muitos estudantes desconheciam o sistema, mas que lá não havia opção a marcar na inscrição. **A tese sustenta menos do que o capítulo lhe atribui.**
- **IFC Concórdia** ([Vasconcelos, 2024](https://profept.ifc.edu.br/wp-content/uploads/sites/54/2024/10/Dissertacao-Maria-Vasconcelos.pdf)). De 172 estudantes, 32% nunca tinham ouvido falar em cotas antes da inscrição (p. 44). Mais da metade teve dúvidas sobre elas (p. 46). Só ouviu quem entrou, e não mediu quem tinha direito e deixou de usar.

**Escolheu a reserva errada ou não comprovou**
- **Ifes, cursos técnicos integrados, 2014 a 2018:** de 20% a 45% de indeferimento por ano numa das reservas de escola pública com renda (Alves, 2020, citada por [Martins, IFPB, 2025](https://repositorio.ifpb.edu.br/bitstream/177683/4912/1/DISSERTACAO_FINAL_DEBORA.pdf), p. 20 e 21).
- **IFPB João Pessoa, 2020 a 2024:** dos 815 indeferidos, 350 não tinham feito todo o fundamental em escola pública (p. 67). A autora pede orientação justamente antes da inscrição (p. 69).
- **IFSC Itajaí, 2020 a 2022:** 24,6% das matrículas de cotistas canceladas. Em 113 dos 116 casos, a categoria não combinava com o perfil ([artigo](https://periodicos.ufpb.br/index.php/educare/article/download/72672/42048), p. 21).

**Não usar a cota já foi estratégia.** Pela regra antiga, declarar todas as condições podia piorar a chance ([Aygün e Bó](https://eprints.whiterose.ac.uk/id/eprint/163090/1/AygunBo2020.pdf), p. 2 e 3 do PDF). E, em 2021, 32 de 60 universidades federais não deixavam claro se o cotista concorria também à ampla ([Figueiredo, 2023](https://doi.org/10.24109/2176-6681.rbep.104.5598), resumo).

**O que a dissertação acrescenta à proposta**
- Ela reforça a alternativa mínima: dizer que a reserva existe, para quem é, e em linguagem simples.
- O texto da reserva para pessoas com deficiência deve citar o autismo. O Edital 72/2025 já o inclui (p. 8).
- Quem preenche muitas vezes é a família. A explicação precisa servir também a quem ajuda.
- **Ela não aciona o segundo gatilho da decisão.** Os dados são dos editais técnicos, fora do GPS, e de antes de qualquer simplificação.

**O que as pesquisas mostram juntas:** a orientação precisa evitar dois erros, e não um. Empurrar para a reserva quem não atende é tão ruim quanto deixar de avisar quem atende.

**E o Ifes já desenhou estas perguntas.** O e-book [*Ação afirmativa para ingresso de alunos no Ifes: eu posso?*](http://educapes.capes.gov.br/handle/capes/585674), de 2020, acompanha a dissertação de Jeane de Almeida Alves ([registro](https://repositorio.ifes.edu.br/handle/123456789/783)). Ele traz um quadro (p. 15) que lista todas as opções compatíveis, inclusive a ampla, melhor que o do edital de 2025. Ele também mostra o risco de fazer isso à mão: quem não é PPI nem tem deficiência, com renda acima do limite, recebe a sigla de PPI com deficiência.

## 5. Como seria a experiência com perguntas

- **Quem já sabe não ganha barreira.** A lista completa está na mesma tela, e as perguntas ficam atrás de um botão opcional.
- **Só se pergunta o que o edital prevê.** São duas perguntas na pós e até quatro no técnico. Sem escola pública, para na primeira. Sem reserva, nenhuma.
- **"Não sei" é resposta.** A reserva aparece em "Podem servir, se você confirmar".
- **Mais de uma pode servir.** Todas aparecem, na ordem do edital, com requisito, documentos e item do edital.
- **A calculadora de renda é opcional.** Ela divide o total da casa pelas pessoas e avisa o que não entra na conta. A comissão refaz com os documentos.
- **A escolha é da pessoa.** Ela pode rever respostas e escolher até uma opção que não combina com elas. O texto diz que é orientação e que quem confirma é a comissão.

**A regra não precisa de um motor.** Cada modalidade lista as condições que exige, e a tela confere se a pessoa disse sim a todas. Não há peso, pontuação nem IA. No protótipo, essa conta é a função `avaliar`, de oito linhas ([regras.js](estudo-inscricao-guiada-2027-01-01/regras.js)).

| Quem | Faz o quê | Quanto trabalho |
|---|---|---|
| Instituição | aprova uma vez a lista de condições e o texto das perguntas | cinco condições cobrem os editais técnicos; a de pessoa trans seria a sexta |
| Gestor do edital | marca as condições de cada modalidade | 2 marcas num edital como o 28/2026; 18 num como o 72/2025, mais o limite de renda |
| Comissão | confere que as marcas dizem o mesmo que o texto | a cada edital, e de novo na retificação |

O gesto "Aplicar aos demais Perfis" já existe, e os modelos do GPS trariam as marcas prontas. Não contei com isso nos números.

### Privacidade

| Opção | Ganha | Perde |
|---|---|---|
| **Respostas só na página** (recomendada) | nada novo para proteger | recarregar apaga; sem JavaScript, resta a lista; não se sabe se ajudou |
| Contar só quantos usaram a ajuda | mede uso sem guardar resposta | não diz se a pessoa escolheu melhor |
| Guardar as respostas | retomar depois, estudar o efeito | cor, saúde e renda de quem nem usou a reserva; prazo de guarda e encarregado de dados |

A modalidade escolhida já fica guardada hoje e já revela cor ou deficiência. As perguntas não devem aumentar isso.

## 6. As três opções

| | Não fazer nada | **Mínima (recomendada)** | Com perguntas |
|---|---|---|---|
| A pessoa passa sem escolher | sim, num dos seis modelos | não | não |
| Sabe o que cada reserva pede | só lendo o edital | sim | sim |
| Sabe que concorre também à ampla | só lendo o edital | sim | sim |
| Com 2 reservas | 1 lista | 3 cartões | 3 cartões e 2 perguntas |
| Com 8 reservas | lista de siglas | 9 cartões, 2,3 telas de celular | até 4 perguntas, e só o que combina |
| Calcular a renda | não ajuda | não ajuda | ajuda |
| Trabalho do gestor | nenhum | revisar um texto por reserva | o texto e as marcas |
| O que se constrói | nada | uma tela, um campo na composição, um campo no banco, três modelos | tudo da mínima, mais a estrutura de condições, a validação, a retificação e as perguntas |
| Risco principal | segue a dúvida | texto ruim ou desatualizado | orientação errada com cara de oficial |

"2,3 telas" é a altura medida no protótipo (1.852 px) numa tela de 812 px.

**O que entra na mínima**
1. Cartões no lugar do seletor, como nos grupos, **sem nada marcado**.
2. Uma explicação curta em cada reserva, na descrição que já existe. Falta oferecê-la na composição, mostrá-la no portal e preenchê-la nos três modelos com reserva.
3. A frase "quem escolhe uma vaga reservada também concorre à ampla".
4. Na revisão, uma linha dizendo a consequência: "Você não vai concorrer às vagas reservadas".

**A parte grande é o item 1.** Sem um campo que registre "a pessoa escolheu", dá para exigir a escolha na tela, mas, pelo que li no código, quem abrir a revisão pelo endereço ainda envia pela ampla sem ter escolhido. Os itens 2 a 4 não dependem desse campo. Se ele parecer demais, comece por eles.

**O que faria passar para as perguntas:** um edital com condições combinadas a caminho do GPS, ou um teste em que as pessoas errem a escolha mesmo com os cartões.

**Equidade de acesso como quarto pilar:** faz sentido como direção. Eu esperaria a mínima no ar e um teste com pessoas antes de anunciá-la.

## 7. Perguntas que só você ou a instituição respondem

**Você**
1. A ampla deixa de vir marcada, com o campo novo no banco? Muda a DP-14. *(Em aberto, como decisão separada.)*
2. O GPS vai conduzir os editais técnicos com oito reservas? É o que decide se as perguntas se justificam. *(Respondida em 01/01/2027: sem previsão no início.)*
3. Qual era a dissertação lembrada? *(Respondida em 01/01/2027: a de Carlos Henrique Morellato.)*

**A instituição**
4. Quem aprova o texto que explica cada reserva? Ele entra no PDF do edital? Hoje a descrição não é impressa.
5. Quem tem renda até o limite pode escolher uma reserva sem limite de renda? Os requisitos permitem, e o quadro do edital não mostra.
6. Quem falta à entrevista fica na ampla ou é eliminado? O 57/2026 diz as duas coisas.
7. Há números dos processos anteriores: inscritos por modalidade, reservas não preenchidas e indeferimentos por motivo? São eles que dizem o tamanho do problema aqui.

**Teste antes de construir:** mostrar os protótipos a cinco a oito pessoas de fora do Ifes, com um perfil fictício cada, e ver se escolhem uma opção compatível e sabem dizer por quê.

## 8. O que foi verificado e o que não foi

**Verificado**
- As duas primeiras configurações da seção 2, na tela real. Os seis modelos, na versão mais recente de cada um.
- Os editais citados, no PDF. Do IFPE, só o guia em linguagem simples.
- As páginas citadas das pesquisas. Na de Morellato, refiz as somas do gráfico 7, e elas fecham. Exceções: Alves (2020), citada por terceiros, e Figueiredo (2023), só o resumo.
- Os protótipos, a 375 e 1280 px: nove telas e cinco percursos com pessoas de exemplo, sem rolagem lateral nem erro no navegador.

**Suposto**
- Que explicar muda a escolha. Nenhuma pesquisa que li mediu isso. A de Morellato propõe um plano de comunicação, e não testa o efeito dele.
- Que há, nos editais do Cefor, gente com direito que não usa a reserva. Não há produção nem dado.
- Como o gestor nomearia oito reservas no GPS. A tela "Hoje" do curso técnico é uma simulação.

**Não consegui ler:** a dissertação de Alves; o artigo de Souza e outros sobre o IFMT (2020), do qual só vi o resumo; e a dissertação de Beserra (IFPE), que o site recusou.

**Não testado:** leitor de tela e pessoas reais.

## 9. Protótipos

[index.html](estudo-inscricao-guiada-2027-01-01/index.html) abre sem servidor. A faixa escura troca a tela (hoje, mínima, com perguntas), o edital e a pessoa de exemplo. Editais e pessoas são fictícios.

| Percurso | O que mostra |
|---|---|
| Hoje, pós-graduação, "Revisar inscrição" | passa pela ampla sem escolher |
| Mínima, pós-graduação | três cartões, nada marcado |
| Com perguntas, técnico, Marina | quatro reservas compatíveis, e não uma |
| Com perguntas, técnico, Davi | pessoa preta com deficiência vê as duas opções |
| Com perguntas, técnico, Lúcia | "não sei" a renda, com a calculadora |
| Com perguntas, técnico, Renato | bolsa em escola particular: uma pergunta e a ampla |
| Com perguntas, curso sem reserva | nenhuma pergunta |
