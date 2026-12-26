# Research: Operação do Edital publicado — continuidade e ações por intenção (198)

*18/12/2026, sobre a `main` em `ef90d7f6`. Levantado no código; nada percorrido ao vivo nesta sessão.
As marcas **[cód]** dizem arquivo e linha; o que vem da auditoria de 17/12 está marcado **[aud]**.*

## R-001 — O inventário dos atos da gestão, hoje

**Pergunta.** Quantos atos a gestão confirma sobre um Edital, e como cada um responde?

**Achado.** A tabela completa está em [contracts/inventario-dos-atos.md](contracts/inventario-dos-atos.md),
uma linha por rota, com a resposta de hoje e a forma de retorno proposta. O resumo:

- **71 rotas** gravam ato sobre um Edital (69, na revisão da implementação: a Mesa do avaliador e a
  conferência de identidade saíram, e a publicação das convocações entrou; ver o contrato) (mais as do Processo, da elaboração, dos downloads e da
  administração, listadas como fora). Contando os atos multiplexados (`ato` são sete; `retificacao-ato`,
  cinco; `gesto-do-marco`, quatro; `coincidencias-detalhe`, cinco), são mais de noventa gestos.
- **31 já respondem como a regra pede**: 5 voltam ao Edital, onde o Centro responde (publicar,
  encerrar e os demais atos do Edital; comunicado; suspensão e retomada); 26 são telas do marco com o
  bloco da `127`/`139` (ordem, corte, sorteio, ocupação, convocação). A decisão de recurso tem o "Em
  seguida" escrito no próprio modelo, desde a U1.
- **1 sai da gestão**: a publicação do resultado da Etapa (`resultados_da_etapa.py:45`).
- **As demais têm a frase do gravado e param aí**: sem próximo passo, sem quem age, sem volta. A
  Distribuição e as telas dela (7 rotas) têm ainda a trilha sem o Edital. A admissão do recurso não
  tem nem a frase.
- Não se usa `django.contrib.messages`: a frase vem da sessão (gravada no `POST`, lida com `pop` no
  `GET`) ou de `?ato=`, `?feito=`, `?julgado=`. O "Em seguida" das telas novas se lê no mesmo sinal,
  como o bloco do marco já faz (só depois de um ato, e uma vez).
- Nenhum teste percorre as rotas de ato para conferir o retorno. Há quatro testes que iteram o
  resolvedor de URLs, que servem de molde (`tests/integration/sorteios/test_superficies_da_semente.py`,
  `_descer`), e os de retorno caso a caso (`test_andamento_transicoes.py`,
  `test_chegada_e_volta_nos_cenarios.py`, `test_reavaliacao_pelas_telas.py`).

**Decisão.** O inventário é a âncora da FR-10008 e da FR-10010, e mora no código de teste
(`tests/interface/test_continuidade_dos_atos.py`), com a forma de retorno de cada rota. O documento do
contrato é a leitura para gente; o teste é a fonte.

## R-002 — De onde sai o "Em seguida"

**Pergunta.** Qual derivação diz o próximo passo e quem age, sem gravar estado nem criar motor?

**Achado.** Existem três, e não se sobrepõem **[cód]**:

| Fonte | Escopo | Quem usa hoje |
|---|---|---|
| `views._proximo_nesta_lista` → `andamento.da_lista` (`127`, `139`) | a lista e o marco do ato | sorteio, ordenação, corte, ocupação, convocação, documentos da convocação (`_proximo_nesta_lista.html`) |
| `em_aberto.do_edital` (U1, #637) | o Edital inteiro, na composição do Centro (`centro.compor`), com recorte opcional por natureza | a decisão de recurso (`views.py:13868`) e a confirmação de encerrar (`encerramento.py:85`) |
| o próprio Centro | o Edital inteiro | os atos que redirecionam ao Centro com `?ato=` (publicar, encerrar), o comunicado e a suspensão |

**Decisão.** O "Em seguida" das telas novas é `em_aberto.do_edital`, recortado pelas naturezas que o
ato move (D-002 da spec). Nada novo na derivação: o recorte por natureza já existe. O que se acrescenta
é o **limite de três** e o "e mais N no Centro" (FR-10003), que é apresentação.

| Ato | Naturezas do recorte (`andamento.*`) |
|---|---|
| consolidar, registrar ocorrência, distribuir, impedir, reabrir, encaminhar | **sem recorte** (revisto na implementação): o próximo passo depois da Etapa é muitas vezes de outra frente — a ordem da lista —, e o recorte o esconderia |
| publicar o resultado da Etapa | `PUBLICAR_ETAPA`, `RECURSO`, `RESULTADO`: sem recorte, o definitivo, que espera, caía no "e mais N" atrás de providências de outras frentes (C22) |
| decidir recurso | `RECURSO`, `REAVALIAR`, `RESULTADO`, `PUBLICAR_ETAPA` (o recorte de hoje, mantido) |
| admitir e instruir recurso | `RECURSO`, `INSTRUIR` |
| agenda, avisos, formalização, validade, publicações, coincidências | sem recorte: as três primeiras do Centro |
| cadeia da Retificação | nenhum: o "Em seguida" é o passo seguinte **da Retificação** (R-006) |

**Alternativas recusadas.** Um "próximo" escolhido por prioridade (o estudo de continuidade de 10/11,
"O que não fazer"); uma tabela de transições "depois de X vem Y" escrita à mão — é motor de fluxo com
outro nome, e diverge do estado real na primeira Retificação.

**Custo.** `em_aberto.do_edital` deriva o andamento do Edital inteiro. Na resposta de um ato, uma vez,
é o custo do Centro — o mesmo que a pessoa pagaria ao voltar a ele. Medido e preso por teste no plano
(SC-3806).

## R-003 — Um bloco só

**Pergunta.** O bloco do "Em seguida" já existe?

**Achado.** Existe escrito **dentro** de `recurso.html` (linhas 18 a 22) **[cód]**: a frase do
gravado, "Em seguida, neste Edital: …" e a volta. É o padrão a generalizar.

**Decisão.** Extrair um parcial, `interface/_em_seguida.html`, com os mesmos elementos e as mesmas
classes de estilo da `139` (`proximo-nesta-lista`, `retorno-ao-centro`), e usá-lo no recurso e nas
telas novas (FR-10015). O bloco do marco (`_proximo_nesta_lista.html`) fica como está: responde a uma
pergunta mais estreita, e melhor, nas telas do marco (FR-10006).

**Alternativa recusada.** Fundir os dois blocos num só, com um modo "lista" e um modo "Edital": um
parcial com dois comportamentos é mais difícil de ler que dois parciais pequenos, e o do marco não
muda.

## R-004 — A volta não guarda a origem

**Pergunta.** "Como volto" é para onde eu estava, ou para o Edital?

**Achado.** A `139` respondeu "o Centro" (FR-4770 da `139`), e a equipe não reclamou disso na
auditoria **[aud]**. As pessoas chegam a um ato por três portas — o Centro, Minhas atividades, a
lista de Processos —, e a barra sempre leva às duas últimas.

**Decisão.** Volta ao Centro, e à lista da própria tela quando ela existe (D-004 da spec).

**Alternativa recusada.** Parâmetro `?de=` ou sessão com a origem: estado novo, um caminho a mais a
testar por tela, e o risco de levar a pessoa a uma lista que o ato acabou de esvaziar.

## R-005 — A publicação do resultado da Etapa sai da gestão

**Achado.** `resultados_da_etapa.py:45` redireciona para `portal:resultado-da-etapa` depois de
publicar **[cód]**, e `resultados_da_etapa.html` não declara a trilha (B4 **[aud]**). As outras
publicações (resultado do marco, inscrições) respondem na gestão.

**Decisão.** Responder na própria tela da gestão, com a frase do que foi publicado, o link do
documento no portal, o "Em seguida" (R-002) e a volta (FR-10011). A trilha ganha o Edital. "Entenda o
ato" usa o módulo de conceitos do Centro (`conceitos.py`), como as outras publicações — sem texto
novo se o conceito da publicação do resultado da Etapa já existir; se não existir, um conceito novo
em `conceitos.py`, que é onde a `136` os mantém.

## R-006 — A cadeia da Retificação

**Achado.** Enviar, homologar e publicar a Retificação são atos de papéis diferentes (Elaborador,
Homologador, Publicador) **[aud]**. O Centro já sabe dizer quem age na Retificação em curso: "aguarda
‹papel›" (`retificacoes_em_curso`, `passo.papel`, `centro_do_edital.html`) **[cód]**.

**Decisão.** A resposta de cada passo diz o passo seguinte **da Retificação**, com o papel, pela mesma
leitura que o Centro usa para "Retificação em curso", e leva ao Edital (FR-10014). Não é o
`em_aberto.do_edital`: a Retificação em curso não é providência do andamento, é um bastão próprio da
`103`.

## R-007 — A trilha das telas da Etapa

**Achado.** Distribuição, Resultados e Conclusões recebem `edital.id` na rota, e a trilha é
*Processos › código › Alocação por Etapa › Etapa* **[cód]** (`resultados.html:6`, `conclusoes.html:7`).
A `139` deixou a migalha de fora porque o lugar do Centro nela estava em aberto; a `138` pôs o Centro
na rota do Edital.

**Decisão.** *Processos › código › Edital N/AAAA › Etapa › …* (D-007 da spec). "Alocação por Etapa"
continua na página do Processo e na lista, onde já está.

## R-008 — O conjunto de ações já é a fonte da OP-2

**Achado.** `acoes.do_edital` (`104`) calcula, num lugar só, o que a pessoa pode fazer com o Edital,
**pelo estado e pela permissão**, e com o motivo quando não pode **[cód]** (`acoes.py:300`). Retificar
(`pode_retificar`: publicado e `retificacao:elaborar`), inscrições (estado e `inscricao:consultar`),
suspender ou retomar (publicado, chave `SUSPENSAO_DAS_INSCRICOES`, `pode_suspender`), encerrar e
cancelar (`atos.disponiveis`). Os comunicados e os avisos são lidos pelo Centro à parte
(`comunicados_no_centro.permissoes`, `pode_ver_avisos`). O Centro já reparte o conjunto em
`hierarquia` (principal, secundárias, terminais).

**Decisão.** O cartão por intenção é uma **segunda repartição** do mesmo conjunto, ao lado de
`hierarquia` (D-005 da spec): uma função que recebe o conjunto e as duas permissões e devolve as
intenções, na ordem da FR-10016. Nenhuma pergunta nova ao banco.

**O que a regra do usuário pede além do que a `104` faz.** A `104` mostra a ação **desabilitada**,
com motivo, quando é previsível que o ato será recusado (o relatório antes da publicação, o kit fora
de estado, a suspensão sem o que suspender). A regra do usuário diz *"não disponibilize ações …
não habilitadas"*: no cartão, a ação com motivo **não entra** (FR-10018). No cartão de consultas, que
a spec não muda, continua como está.

## R-009 — "Quem pode" sem nomear permissão

**Achado.** A frase de hoje sai de `seguranca/application/authorization.py` (`frase_do_aviso`,
FR-543c e FR-543d da `037`): *"Peça a alguém com a permissão de retificar …"* **[cód]**. O andamento
tem os nomes de papel que o Centro usa (`andamento.PAPEIS`: "Quem elabora Retificações", "Quem publica
resultado") **[cód]**.

**Decisão.** A linha que a pessoa não pode praticar (`Q-OP-1`: só a quem conduz) usa o nome do papel do
andamento, e não a frase da permissão. A frase da `037`, nas recusas, **não muda**: ela responde a um
ato tentado, e é a que a FR-486 da `033` prende. A pergunta "a pessoa pode?" é a mesma que o conjunto
de ações já responde; "quem pode?" é uma tabela fixa por intenção (retificar → quem elabora
Retificações; comunicado → quem escreve, e quem publica; inscrições → o Gestor; suspensão e
encerramento → o Gestor), escrita uma vez ao lado da repartição.

**Por que tabela fixa, e não o resolvedor da `161`.** O resolvedor nomeia **pessoas** com vínculo
vigente, e ainda não existe. O cartão nomeia **papéis**, que não dependem de quem está na unidade. Se a
`161` entrar, o cartão pode passar a nomear pessoas — fora desta spec.

**Quem conduz** (`Q-OP-1`): `pode_gerir_comissao(ator, edital.processo)`, a mesma
pergunta que o conjunto de ações já faz para o relatório e a formalização.

## R-010 — Encerrar e cancelar no alto da página

**Achado.** A `136` pôs encerrar e cancelar recolhidos e por último (FR-4741 da `136`): o gesto
excepcional não pode ficar no lugar da próxima ação. Os dois levam à tela do ato (`interface:ato`),
que mostra antes o que está em aberto (`encerramento.py`, com `em_aberto.do_edital` desde a U1)
**[cód]**.

**Decisão.** No cartão, por último, em peso fraco, como link para a tela que confere (D-006 da spec).
O cartão não é "O que fazer agora", e o link não pratica o ato. A validação testa a hipótese (tarefa
B5); se a equipe estranhar, os dois voltam ao recolhido.

## R-011 — Onde o cartão fica, e o estreito

**Achado.** "O que fazer agora" e o detalhe da fase são as duas colunas de `.cc-grade` **[cód]**
(`centro_do_edital.html`, `telas/centro.css`). O W2 põe o cartão ao lado de "O que fazer agora".

**Decisão de plano, a confirmar na validação.** O cartão entra **dentro** da coluna de "O que fazer
agora", logo abaixo dela, e não como terceira coluna: a grade continua com duas, e no estreito tudo
empilha na ordem de leitura (o que é meu → o que mais posso fazer → o detalhe da fase). Estilo em
`telas/centro.css`, sem inline (UX-1703).

**Revisto em 26/12/2026 pela 225 (FR-12760).** O cartão passou para a coluna do detalhe da fase, abaixo
dele: na de "O que fazer agora" ele a alongava enquanto a outra ficava em branco (no C11, a 1366 px, a
página caiu de 3.507 para 3.070 px). A grade continua com duas colunas; no estreito, a ordem é o que é
meu → o detalhe da fase → o que mais posso fazer. A primeira dobra da UX-1701 continua aberta.

## R-012 — O teste do inventário

**Pergunta.** Como a suíte acha a rota de ato que ninguém classificou?

**Achado.** O guardião da `033` (`tests/test_gramatica_das_portas.py`) usa lista literal de módulos, e
o próprio comentário registra o defeito: cada módulo novo precisa entrar à mão **[cód]**. As rotas da
gestão estão todas em `interface/urls.py` (224 `path`) **[cód]**.

**Decisão.** A âncora é o **resolvedor de URLs**, e não uma lista de módulos: o teste percorre as rotas
do namespace `interface` cujo padrão tem o identificador de um Edital (`edital_id` ou equivalente) e
cuja view aceita `POST` (decorador `require_http_methods`/`require_POST`, lido do código da view), e
exige que cada uma esteja no inventário. Rota nova com Edital e `POST` sem linha reprova. As formas
*Centro*, *bloco* e *série* são conferidas por casos de interface nos cenários, uma rota por forma no
mínimo, e todas as rotas *bloco* por uma checagem de template (o modelo da resposta inclui
`_em_seguida.html`).

**Alternativa recusada.** Percorrer todas as rotas com `POST` válido para provar a resposta: exige um
cenário montado por rota (dezenas), e a regra da FR-10009 já está no inventário; o que precisa de prova
com banco é uma rota por forma e as rotas que esta spec muda.

## R-013 — Operação e ajuda (a governança de 17/12)

| Pergunta | Resposta |
|---|---|
| Cria responsabilidade operacional? | Não. Nenhum ato, papel ou pendência novos |
| Gera pendência para Minhas atividades? | Não. A nota de cobertura passa a nomear o cartão (FR-10024) |
| Altera um fluxo existente? | Sim: o retorno de 38 rotas de ato (R-001) e o lugar de cinco ações no Centro |
| Muda tutorial ou ajuda contextual? | "Entenda o ato" entra na publicação do resultado da Etapa; nenhum tutorial existe ainda (onda 5) |
| Pede procedimento novo? | Não. Os tutoriais da operação ("mudar uma data", "publicar o resultado", "decidir recurso") ficam mais curtos: o último passo de cada um passa a ser "leia o Em seguida" |

## R-014 — O que validar, e com qual cenário

Ver [validacao-com-a-equipe.md](validacao-com-a-equipe.md). Em uma frase: **A** não depende de
hipótese (estende a convocação e a `139`) e se confirma depois, no C05 e no C22; **B** depende (a
pessoa procura pela intenção, no alto) e se valida antes, no C13, no C02 e no C14, com o Centro de hoje
e o W2 lado a lado.

## R-015 — Achados laterais, registrados e não corrigidos

Vistos no levantamento do R-001, fora do escopo; ficam como registro para o usuário:

- **A frase da suspensão não aparece na página anterior.** `suspensao.py:106` grava o retorno na
  sessão e volta à página do Edital; o Centro o desenha (`centro_do_edital.html:24`), e o `detalhe.html`
  não. A sessão é consumida nos dois casos (`views.py:4471`). Só acontece quando a derivação do
  andamento falha num Edital publicado, porque o Edital suspenso sempre tem Centro: a frase some, e o
  ato fica sem resposta.
- **A trilha das coincidências de CPF não passa pelo Edital** (*Processos › Coincidências de CPF ›
  Análise*), embora a fila seja aberta a partir do Edital. Esta spec dá a volta ao Centro na resposta
  dos atos dela, e não mexe na trilha.
- **A página do Processo diz só "Ato registrado."** depois de ativar, encerrar ou cancelar o Processo,
  sem o nome do ato (`processo_detalhe.html:37`). Fora: é ato sobre o Processo.
