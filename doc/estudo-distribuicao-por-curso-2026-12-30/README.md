# Distribuição de avaliações num Edital com vários cursos

**Data:** 30/12/2026, sobre a `main` em `b25155cfe`. **Natureza:** estudo. Nada do produto mudou, e
nenhuma spec foi aberta. **Pergunta:** num Edital com vários cursos, cada um com a sua banca, como
fazer a inscrição chegar à banca certa?

> **Vocabulário.** No GPS o curso é um **Perfil** do Edital, e o Perfil também pode ser um polo ou uma
> disciplina. Aqui, "curso" e "Perfil" são a mesma coisa. "Rodízio" é a proposta automática da seção
> "Distribuir o que falta".

## Resposta curta

1. **O problema existe e é grande quando há bancas por curso.** Com quatro cursos e quatro bancas
   alocadas à mesma Etapa, o rodízio mandou **41 de 54 inscrições à banca errada**. Na proporção do seu
   exemplo (180, 120, 90 e 150 inscritos), são cerca de **403 de 540: três em cada quatro**.
2. **Nada avisa nem impede.** A tela de Distribuição não diz o curso, a atribuição errada sai com
   "1 atribuída." em verde, e a avaliação da banca errada foi concluída e consolidada sem recusa.
3. **A menor correção resolve o caso descrito:** mostrar o curso, filtrar por ele e fazer o rodízio
   respeitar o filtro. Na simulação, o erro caiu de 402 para zero. Não muda tabela nem permissão.
4. **Só coluna e filtro não bastam.** Sem o terceiro item, o rodízio continua repartindo todos os
   cursos, e a presidência volta a marcar inscrição por inscrição.
5. **Não recomendo alocar avaliador por curso agora.** Não achei Edital do Cefor que diga haver
   banca por curso. O que varia por curso em pelo menos dois deles é a **tabela de pontos**, e isso pede
   outra solução (alternativa D), que faria a banca por curso vir junto.

O achado não é novo: está registrado desde setembro como decisão pendente
[DP-11](../decisoes-pendentes-da-consolidacao.md), com a recomendação "coluna e filtro de Perfil já". O
que este estudo acrescenta é a medida do rodízio, o motivo de a coluna sozinha não bastar e o
levantamento dos Editais.

## 1. Onde o curso aparece hoje

O dado está gravado em toda inscrição (`Inscricao.profile_id`, `inscricoes/models.py:38`), e o nome do
curso está no Edital publicado, que a tela de Distribuição já lê (`interface/views.py:8428`). **Falta
mostrar, e não guardar.** Percorri as telas com o ambiente simulado:

| Tela | Quem usa | Mostra o curso? |
|---|---|---|
| Distribuição: lista, filtros e carga | presidência | **Não** ([captura](capturas/01-distribuicao-sem-curso.png)) |
| Proposta do rodízio | presidência | **Não** ([captura](capturas/02-rodizio-com-as-oito-pessoas.png)) |
| Conferência da retirada | presidência | **Não** ([captura](capturas/08-retirada-sem-curso.png)) |
| Impedimentos e Ocorrência | presidência | **Não** |
| Resultados e Conclusões da Etapa | presidência | **Não** |
| Montagem da agenda da Etapa | presidência | **Não** ([captura](capturas/10-agenda-automatica-ignora-o-curso.png)) |
| Classificação, uma página por curso | presidência | **Sim**, com protocolo e nome ([captura](capturas/05-classificacao-unica-lista-por-curso-da-presidencia.png)) |
| Percurso de cada pessoa | presidência | **Sim**, uma pessoa por vez |
| Inscrições do Edital | Gestor | **Sim**, com coluna e filtro ([captura](capturas/11-inscricoes-da-gestora-ja-tem-filtro-e-coluna.png)) |
| Minhas atividades e lista da Mesa | avaliador | **Não**: só protocolo e situação ([captura](capturas/06-mesa-sem-curso.png)) |
| Inscrição aberta na Mesa | avaliador | **Sim** ([captura](capturas/07-inscricao-aberta-mostra-o-perfil.png)) |
| Lista de recursos e recurso aberto | julgador | **Não** ([captura](capturas/13-recurso-sem-curso.png)) |

Dois pontos pesam na prática:

- **A presidência sem outro papel não abre a lista de Inscrições** (a tela respondeu 403). A única lista
  por curso ao alcance dela é a página da Classificação, que existe para outra coisa.
- **A Mesa foi desenhada com o curso.** O modelo de tela da spec `012` diz "Inscrição 0234 — Professor
  de Informática — Avaliar" (`specs/012-mesa-de-avaliacao/spec.md:1032`). A lista publicada não o mostra
  (`minha_etapa.html:101`).

## 2. O que acontece com quatro cursos e quatro bancas

**A simulação.** Um Edital com Pedagogia (18), Letras (12), Matemática (9) e Informática (15): um décimo
do seu exemplo. Oito avaliadores, dois por curso, todos alocados à Etapa "Prova didática", que é o único
jeito de alocar hoje. Uma avaliação por inscrição.

### O rodízio

| Inscrição de | foi para Pedagogia | Letras | Matemática | Informática | Certas |
|---|---|---|---|---|---|
| Pedagogia (18) | **3** | 4 | 5 | 6 | 3 |
| Letras (12) | 3 | **4** | 1 | 4 | 4 |
| Matemática (9) | 2 | 3 | **3** | 1 | 3 |
| Informática (15) | 5 | 3 | 4 | **3** | 3 |

**13 de 54 certas.** É o que o acaso daria com quatro bancas: o rodízio percorre as inscrições pela ordem
do protocolo, que é sorteado, e entrega cada uma a quem tem menos carga
(`avaliacoes/domain/rodizio.py:90`).

Em escala cheia, com a mesma função do sistema e dez ordens de protocolo sorteadas:

| Etapa | Atribuições | À banca errada | Inscrições sem ninguém do próprio curso |
|---|---|---|---|
| 1 avaliação por inscrição, bancas de 2 | 540 | 391 a 418 (75%) | cerca de 403 |
| 2 pareceres, bancas de 2 | 1.080 | 797 a 831 (75%) | cerca de 286 |
| 3 pareceres, bancas de 3 | 1.620 | 1.195 a 1.245 (75%) | cerca de 216 |

As duas últimas linhas valem para Etapa que decide por pareceres. A Etapa **pontuada** com mais de uma
avaliação não funciona hoje: tentei publicar a prova com duas, e o GPS recusou, porque o Edital não tem
como declarar a combinação das notas (`resultados/domain/regra.py:78-82`).

**Escolher só a banca de um curso não ajuda.** Marquei as duas pessoas de Pedagogia: a proposta deu a
elas as 54 inscrições ([captura](capturas/03-rodizio-so-com-a-banca-de-pedagogia.png)). O rodízio deixa
escolher **as pessoas**, e nunca **as inscrições**.

### À mão

Dá para acertar, com este caminho: abrir a Classificação do curso para saber quem é dele, voltar à
Distribuição, percorrer as três páginas e marcar uma a uma. Distribuir três cursos (39
inscrições) custou **55 marcações em 16 envios**. O quarto curso saiu pelo rodízio, que
só enxerga o que ainda falta ([captura](capturas/09-rodizio-do-ultimo-curso.png)). É um truque útil, e
serve só para o último.

Na escala do exemplo, deixando Pedagogia para o fim, seriam ao menos 360 inscrições marcadas a olho, por
Etapa (conta minha, não medida).

## 3. Algo impede a banca inadequada?

**Não.** Mandei uma inscrição de Informática a uma avaliadora de Pedagogia. O sistema aceitou, sem aviso
([captura](capturas/04-banca-errada-aceita-sem-aviso.png)). Ela pôde concluir, e a consolidação aceitou.

| Regra que existe | Serve para isto? |
|---|---|
| Só recebe inscrição quem está alocado à Etapa (`012`, FR-011) | Não. A alocação é à Etapa inteira (`comissoes/models.py:76`) |
| Impedimento entre uma pessoa e uma inscrição (`012`, FR-042) | Não. É conflito de interesse, um por vez e com motivo. Usá-lo como filtro de área exigiria 3.240 registros no exemplo (540 × 6), todos com um motivo falso |
| Conflito de horário (`179`, FR-8205) e exposição ao parecer alheio (`165`, FR-7082) | Não. Tratam de outra coisa |
| O avaliador só abre o que lhe foi atribuído (`avaliacoes/domain/autorizacao.py:42`) | Em parte. Quem é de Pedagogia **não vê** as inscrições de outro curso. O risco é avaliar o que não devia, e não bisbilhotar |

O avaliador só percebe o engano ao abrir a inscrição, e a Mesa não tem botão para devolvê-la. Ele precisa
avisar a presidência por fora.

## 4. Coluna e filtro resolvem?

Resolvem a distribuição manual: com o filtro, "selecionar as 25 desta página" passa a valer para um curso
só. O que continua sem solução:

| Situação | Com coluna e filtro | O que falta |
|---|---|---|
| **Rodízio** | Continua repartindo todos os cursos | Fazê-lo respeitar o filtro. Por isso entra na alternativa A |
| **Reavaliação por recurso** | O rodízio já não a propõe: é sempre à mão. Na simulação, uma reavaliação de Pedagogia foi aceita pela banca de Matemática | A coluna ajuda a acertar; nada impede o erro |
| **Troca de avaliador** | O filtro acha as inscrições do curso que ficaram sem ninguém | A presidência precisa lembrar quem mais é daquele curso |
| **Agenda da Etapa (`167`, `179`)** | Criei uma banca por curso, e o preenchimento automático acertou **14 de 54**: ele segue a ordem alfabética (`167`, FR-7213) | Mostrar o curso na montagem. Preencher por curso é assunto separado |
| **Etapa só para algumas modalidades (`163`, `171`)** | A participação é decidida antes; o filtro por curso se soma a ela | Nada, a meu ver. A comissão de heteroidentificação costuma ser uma só para todos os cursos |
| **Retificação que muda os Perfis** | O nome vem da versão vigente, e o identificador do Perfil não muda com o nome. Curso acrescentado aparece no filtro | Curso retirado com inscrições: a linha precisa dizer "não informado", como a Mesa já faz. Não exercitei este caso |

## 5. As alternativas

- **A — Ver, filtrar e distribuir por curso.** Coluna e filtro na Distribuição, e o rodízio trabalha
  dentro do filtro. Sem filtro, num Edital com mais de um curso, a proposta avisa que mistura cursos. O
  curso aparece também na retirada e na lista da Mesa.
- **B — Alocar o avaliador a cursos.** Na alocação à Etapa, escolher um ou mais cursos; vazio continua
  sendo todos. É o molde da conferência da convocação (`AlocacaoAConferencia`,
  [captura](capturas/12-alocacao-por-etapa-e-conferencia-por-perfil.png)) e da formalização
  (`DesignacaoParaFormalizacao.perfis`).
- **C — Banca como cadastro próprio,** com nome, integrantes e cursos.
- **D — Etapa que vale só para alguns cursos,** como a `163` já faz com a Modalidade. "Prova de títulos —
  Letras" e "Prova de títulos — TADS" seriam Etapas diferentes, cada uma com a sua equipe e a sua tabela
  de pontos. A `163` deixou a porta aberta para isso (D-009).

| | **A** | **B** | **C** | **D** |
|---|---|---|---|---|
| Rodízio no exemplo | 4 propostas, **0 erros** | 1 proposta, **0 erros** | como B | uma proposta por Etapa |
| Impede o erro? | **Não.** Evita: a presidência ainda escolhe as pessoas | **Sim**, à mão e no rodízio | sim | sim, por construção |
| Distribuição manual | Filtra e seleciona a página | Além disso, recusa quem não é do curso | como B | cada Etapa só mostra os seus |
| Impedimentos | Não mudam | Não mudam. Banca pequena com impedido deixa inscrição sem ninguém | idem | idem |
| Troca de avaliador | Filtro mais memória | O sistema sabe quem pode substituir | sabe, por banca | sabe, pela alocação da Etapa |
| Recurso e reavaliação | À mão, com o curso à vista | Só quem é do curso; pode faltar pessoa diversa da que avaliou | idem | idem |
| Agenda por banca | Continua à parte | Continua à parte | Poderia unir as duas "bancas" | Uma agenda por Etapa, que resolve |
| Tabela de pontos por curso | Não resolve | Não resolve | Não resolve | **Resolve** |
| Rastreabilidade | A trilha já guarda quem atribuiu, a quem e qual inscrição | Além disso, guarda de quais cursos a pessoa era | guarda a banca | norma publicada no Edital |
| Mudança no banco | **Nenhuma** | Uma coluna na alocação | Tabelas novas | Conteúdo publicado do Edital |
| Regras a emendar | `012` FR-107 | `011` FR-041 e a seção 22; `012` FR-011, FR-085 e FR-107; `161` FR-6913 | as de B, mais `167` FR-7202 e `179` FR-8200, que proíbe guardar composição de banca | `163` FR-6960 a FR-6980, com destaque para a FR-6964; `146` (P-5); `013` (progressão) |
| Tamanho | **Pequeno** | Médio | Grande | Grande |
| Risco de regressão | Baixo | Médio | Alto | Alto |

Notas sobre a tabela:

- **A emenda de A.** A FR-107 da `012` diz que a regra do rodízio "não há perfil", e a FR-019 proíbe
  "balanceamento por perfil" antes de haver uso real. Trabalhar dentro de um filtro escolhido pela
  presidência não é balancear por Perfil, mas o texto precisa dizer isso. A `179` fez a mesma emenda para
  a agenda.
- **O modelo de B.** Se um dia for feita, uma **lista de cursos na mesma linha** da alocação é mais segura
  do que uma linha por curso. O sistema conta com uma linha por pessoa e Etapa
  (`comissoes/models.py:95`), e a tabela aparece em 14 arquivos do produto. Duplicar linhas repetiria
  nomes e contagens. A mensagem da proposta também muda: sem ninguém de Matemática, o rodízio de hoje explicaria
  as 90 inscrições sem dono como "impedimento", que seria falso.
- **B não é mudança de acesso.** A DP-11 a tratou como risco de vazamento entre cursos. Conferi, e o
  avaliador já só abre o que lhe foi atribuído. B limitaria a quem se **atribui**, e não o que se vê.

### Quando A deixaria de bastar

1. O Edital ou uma portaria **nomeia banca por curso**, e uma avaliação feita por outra pessoa pode ser
   anulada. Aí o erro precisa ser impossível: **B**.
2. A comissão é grande, e quem distribui **não sabe de cabeça** de que curso é cada avaliador: **B**.
3. A tabela de pontos muda por curso e a instituição quer lançá-la item a item no GPS: **D**, que dispensa
   B nessa Etapa.
4. Cada curso tem um coordenador que distribui **só o seu**: nem A nem B; é outra discussão, de
   presidência por curso.

## 6. Contornos de hoje e Editais reais

| Contorno | Funciona? | Custo |
|---|---|---|
| **Um Edital por curso, no mesmo Processo** | Sim: cada Edital tem as suas Etapas, e a comissão é uma só (`comissoes/models.py:79-83`). Verificado na leitura do código, e não na simulação | Quatro elaborações, homologações e publicações; cada Retificação comum, quatro vezes; a matriz de alocação com quatro vezes mais colunas; e o limite de inscrições por candidato deixa de valer entre cursos, porque é por Edital |
| **Uma Etapa por curso, no mesmo Edital** | **Não.** Toda Etapa alcança todos os cursos. Quando só Pedagogia teve resultado, os outros 36 candidatos ficaram "aguardando a Etapa anterior" na Etapa seguinte. E usar a Modalidade para separar cursos é barrado: a Etapa restrita não pode ser classificatória nem alcançar a ampla concorrência (`163`, FR-6964 e FR-6968) | — |
| **À mão, com a Classificação ao lado** | Sim (seção 2) | Uma marcação por inscrição, sem conferência |

**O que os Editais do Cefor mostram.** Usei a leitura de 53 Editais feita em 16/12
([biblioteca de modelos](../biblioteca-de-modelos-2026-12-16/LEIA-ME.md)) e busquei "banca" e "comissão"
em seis PDFs de tutores e bolsistas.

- **14 dos 53** têm mais de um Perfil **e** uma Etapa com nota. São os casos em que a pergunta existe. Os
  Perfis são cursos (dois no 140/2025, três no 33/2026, ambos repartidos ainda por polo ou disciplina),
  disciplinas (114/2026, 161/2025, 45/2026), polos (90/2026, 24/2026) ou códigos de vaga.
- **Não achei nenhum que diga haver banca por curso.** Os PDFs falam em "a banca responsável pelo processo seletivo",
  no singular. O 114/2026 é o mais específico: banca de dois membros designados pela comissão, com
  experiência em Moodle, para as dez disciplinas.
- **A tabela de pontos muda por curso** no 140/2025 (Letras e TADS) e no 33/2026 (três cursos). A `146`
  já registrou que não atende o 140/2025 por isso (P-5).
- Os Editais de ingresso por **sorteio** quase não têm este problema: a análise é documental, com o mesmo
  critério para todos.

## Recomendação

**Fazer A, numa spec pequena, e parar aí.** Em ordem:

1. **Distribuição:** coluna e filtro "Perfil", só quando o Edital tiver mais de um. A tela de Inscrições
   do Gestor já tem esse desenho e serve de modelo.
2. **Rodízio dentro do filtro,** com o curso escrito na proposta, e o aviso quando ela mistura cursos.
3. **Curso na conferência da retirada e na lista da Mesa,** para o avaliador notar o engano antes de
   abrir.
4. **Se couber,** a mesma coluna em Resultados, Conclusões, recursos e montagem da agenda. É só exibição.

**Deixar B e D sem construir,** e decidir com as respostas da seção seguinte. Fazer B antes de saber se D
é necessária arrisca construir duas vezes a mesma separação. A nova página Equipe do Processo não precisa
esperar por isto; se B vier, o curso entra na célula já existente de pessoa e Etapa.

## O que depende de você

1. **Autorizar A?** Encerraria a parte "só leitura" da DP-11, pendente desde setembro.
2. **O rodízio respeitar o filtro?** Recomendo que sim. Exige emendar a FR-107 da `012`. Sem isso, A
   resolve só o caminho manual.
3. **Aviso ou recusa?** Em A, a proposta que mistura cursos **avisa**. Recusar atrapalharia a comissão
   única, que é o que os Editais lidos descrevem.

**Perguntas para o Cefor,** que o sistema e os Editais não respondem:

- Existem bancas por curso, disciplina ou polo? Há portaria que nomeie quem avalia o quê?
- Uma avaliação feita por quem não é da área seria nula, ou só indesejável?
- Quantas pessoas avaliam num Edital como o 140/2025 ou o 33/2026, e quem reparte o trabalho?
- A instituição quer lançar a tabela de pontos item a item quando ela muda por curso?

## Limites

- **Verificado na tela ou executando o sistema:** a tabela da seção 1, o rodízio com 54 inscrições, a
  distribuição à mão, a atribuição errada e a sua conclusão, a reavaliação, a agenda e a espera entre
  Etapas (esta com o Edital alterado só em memória, sem a Análise documental e sem corte).
- **Calculado com a função do sistema, sem tela:** os números de 540 inscrições e as linhas "Rodízio" de
  A e B. Em B, simulei o avaliador de outro curso como inelegível. Nenhuma das alternativas existe em
  tela.
- **Inferido da leitura do código e das specs:** tamanhos, riscos, regras a emendar, o contorno de um
  Edital por curso, o efeito da Retificação e a parte de C e D.
- A contagem de marcações é de um roteiro que não erra nem hesita; uma pessoa gastaria mais. Os nomes dos
  avaliadores trazem o curso, o que na vida real não acontece.
- A leitura dos 53 Editais é de 16/12; aqui só a consultei. Silêncio do Edital não prova que não haja
  banca por curso na prática.
- Não rodei a suíte de testes, porque nada do produto mudou.

**Para repetir:** os [roteiros](roteiros/) e as [saídas](roteiros/saidas.txt). `env.sh` e `recriar.sh`
montam o banco; em seguida, `acessos.py`, `medir_rodizio.py` e os `telas_*.py`, na ordem. Os caminhos são
os desta sessão e pedem ajuste. O banco e o servidor usados foram apagados.
