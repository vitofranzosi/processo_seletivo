# Pesquisa: Guia do GPS (GUIA-1)

*21/12/2026, sobre a `main` em `56065694` (com a `202`, #668, e a seção "Operação e ajuda" do modelo,
#667). As decisões de produto estão na spec (`D-001` a `D-007` e as respostas `Q-GUIA-1` a `Q-GUIA-4`);
aqui ficam as técnicas, em `R-NNN`.*

## R-001 — O Guia é um pacote, e não um app

**Decisão.** `backend/processo_seletivo/guia/`, com `catalogo.py` e `tutoriais.toml`, **sem** `apps.py`,
sem modelo e sem migration; a página, o parcial e a folha ficam em `interface/`, como as das Novidades.

**Por quê.** As Novidades são app porque guardam a leitura de cada pessoa (`novidades.Leitura`). O Guia
não grava nada (FR-10726): um app só acrescentaria uma entrada em `INSTALLED_APPS` e uma pasta de
migrations vazia que o guardião da contagem por app (`test_migrations`) passaria a vigiar.

**Alternativa descartada.** Pôr os tutoriais dentro de `novidades/`: misturaria dois arquivos com duas
regras de curadoria, e a decisão quatorze da `168` separou justamente o que mudou do como se usa.

## R-002 — TOML com passos em subtabela, e o rótulo entre « »

**Decisão.** Uma tabela `[[tutorial]]` por tutorial e `[[tutorial.passo]]` por passo, na ordem do
arquivo. O rótulo citado se escreve entre aspas angulares no próprio texto do passo —
`Em «Minhas atividades», abra «Decidir o recurso».` — e é essa marca que a leitura extrai (`D-002`).
Formato completo em [contracts/catalogo-do-guia.md](contracts/catalogo-do-guia.md).

**Por quê.** É o formato das Novidades (decisão sete da `168`: lido sem dependência nova, com texto
em várias linhas e comentário). As aspas angulares são as que o README e as specs já usam
para citar rótulo, e não aparecem em texto corrido de tela: a marca não colide com o conteúdo.
Negrito em Markdown pediria um interpretador; uma lista `rotulos = [...]` separada pode concordar com
a tela e discordar do texto.

**Na página**, a marca se mostra como está — «Decidir o recurso» —, que é a forma textual que a
UX-2402 pede.

## R-003 — Os papéis: duas fontes que já existem, e o nome de cada uma

**Decisão.** A chave de papel do tutorial é uma de:

- uma chave de `seguranca.application.acessos.catalogo()` (`elaborador`, `homologador`, `publicador`,
  `gestor`, `julgador`, `formalizacao`, os de acesso e os institucionais) — o nome mostrado é o do
  catálogo ("Julgador de recursos");
- uma das quatro bases de vínculo de `interface/responsaveis.py`: `presidencia`, `alocacao-a-etapa`,
  `alocacao-a-conferencia` e `designacao` — o nome mostrado é o texto da constante, com inicial
  maiúscula ("Presidência", "Alocação à Etapa").

A tabela das quatro bases é o único texto novo, e vive em `guia/catalogo.py` apontando para as
constantes de `responsaveis` (`PRESIDENCIA`, `ALOCACAO_A_ETAPA`, …): renomeada uma, o Guia acompanha.

**Por quê.** `D-004`. O `andamento.PAPEIS` ("Quem conduz a seleção", "Quem publica resultado") foi
considerado e descartado como fonte: são frases de **responsabilidade** sobre um ato, e não papéis que
alguém reconhece em si para filtrar.

## R-004 — Quem é o papel no cenário: uma tabela da suíte

**Decisão.** A conferência precisa de uma pessoa por papel no cenário. Isso fica em
`backend/tests/guia/atores.py`, só na suíte: o papel da unidade vira o ator `treino.*` que o cenário
já usa para ele, com a chave do papel no seletor (como `test_centro_nos_cenarios.PAPEIS` faz:
`"gestor" → (k.GESTAO, ["gestor"])`); a base de vínculo vira o ator que o cenário vincula
(`presidencia → k.PRESIDENCIA`, `alocacao-a-etapa → k.AVALIACAO_1`, `designacao → k.FORMALIZACAO`). Papel
sem linha na tabela reprova com "o Guia não sabe quem exerce ‹papel› nos cenários" — a primeira leva
acrescenta a linha que precisar.

**Por quê.** A identificação nos testes dos cenários é pelo seletor de demonstração
(`tests/interface/conftest.identificar`), e cada cenário declara os seus atores em
`treinamento/construcao.py`. A tabela não é vocabulário do produto: é a ponte da suíte entre o
vocabulário (R-003) e os atores do gerador.

## R-005 — "Como em produção": o ambiente mínimo, num subprocesso, e as chaves que a suíte mantém

**Decisão.**

1. O que produção liga se lê carregando `config.settings.production` com o `AMBIENTE_MINIMO` de
   `tests/test_configuracao_producao.py`, **importado de lá**, como `tests/test_settings_do_kit.py` já
   importa a `_carregar` (*na implementação*: mover o ambiente para uma fixture, como o plano previa,
   mexeria no teste de produção sem ganho). A leitura para o Guia roda **num subprocesso** (`python -c`, com o ambiente mínimo no
   `env`), que devolve em JSON o valor de cada configuração; o resultado se guarda uma vez por worker.
2. **Configuração declarada** pelo tutorial (FR-10715): reprova se o valor de produção for falso,
   vazio, ou se a configuração não existir.
3. **Renderização como em produção** (FR-10716): durante a conferência, o `settings` recebe o valor de
   produção de toda configuração **booleana** que difere entre produção e a suíte, e de toda
   configuração de texto ou lista que é **vazia** em produção e não na suíte — exceto as de
   infraestrutura, listadas com o motivo em `tests/guia/producao.py`:
   - transporte e sessão (`SECURE_*`, `SESSION_COOKIE_*`, `CSRF_COOKIE_*`, `PORTAL_ATRAS_DE_PROXY`):
     o cliente de teste fala HTTP, e o redirecionamento para HTTPS e o cookie seguro desligariam a
     sessão antes da tela;
   - a entrada da gestão (`INTERFACE_SELETOR_IDENTIDADE`): é por ela que a suíte identifica o papel;
     em produção, a entrada é o diretório institucional, e o que a tela mostra depois dela é o mesmo;
   - os cenários (`CENARIOS_DE_TREINAMENTO`): o banco já está montado quando a tela renderiza.

   **`AMBIENTE_DE_PRODUCAO` não é exceção, e entra verdadeira.** Ela decide conteúdo da gestão — o
   assistente, em `interface/views.py` (`habilitacao.em_producao()`) — e por isso a conferência precisa
   dela no valor de produção. Mas ela também fecha o seletor (`identidade.seletor_disponivel`, `FR-3003`
   da `106`), e a sessão da suíte cairia antes da tela. **A suíte substitui só a entrada**: durante a
   conferência, `identidade.seletor_disponivel` responde verdadeiro para aceitar a sessão e a
   identificação, e **falso para `contexto_identidade`**, que desenha o aviso "Ambiente de
   demonstração" (dentro do conteúdo da lista de Processos) e o link do seletor, que produção não
   mostra (achado 5 do code review do #671). É a
   mesma substituição da exceção da `INTERFACE_SELETOR_IDENTIDADE`, feita no único ponto em que a marca
   de produção a desfaz. *Achado do `/speckit-analyze` de 21/12 (C1): a primeira versão desta decisão
   punha a marca verdadeira sem a substituição, e todo tutorial reprovaria por "não alcança".*

**Medido em 21/12** (`main` em `56065694`): as booleanas que diferem e entram na renderização são
`AMBIENTE_DE_PRODUCAO` (com a substituição da entrada, acima), `ASSISTENTE_PILOTO`,
`KIT_DE_DIVULGACAO_PECA`, `SORTEIO_FONTE_DE_DEMONSTRACAO` e `VERIFICACAO_POR_VIDEO`; `COMUNICADOS_DO_EDITAL` e `SUSPENSAO_DAS_INSCRICOES` são verdadeiras nos
dois, e por isso os tutoriais delas passam (spec, *Dependências*).

**Por quê o subprocesso.** O teste de produção recarrega `config.settings.base` e o devolve no fim; fazer
o mesmo no meio de uma sessão de suíte, com o Django já configurado, arrisca deixar outro caso lendo o
módulo recarregado. O subprocesso custa uma carga por worker e não toca o processo da suíte.

**O ambiente mínimo é do teste de boot**, e o "valor de produção" depende dele: uma chave de
funcionalidade posta lá ligaria em "produção" o que produção não liga sozinha. Um teste prende as
chaves dele a prefixos de infraestrutura, cada um com o motivo (achado 6 do code review do #671).

**Por quê a lista de exceções é explícita**, e não "tudo menos o que quebra": uma exceção é uma
configuração cujo valor de produção a conferência deixa de exercer. Cada uma precisa de motivo escrito,
e o guardião R-010 recusa exceção que não seja configuração existente.

**Alternativa descartada.** Uma lista à mão das "chaves de funcionalidade": a configuração nova que
nascesse desligada em produção ficaria fora dela até alguém lembrar, e é exatamente a lembrança que a
regra do usuário não quer depender.

## R-006 — A rota com identificador: só o que o cenário determina

**Decisão.** A conferência resolve, a partir do cenário, os identificadores `edital_id` e
`processo_id` — o Edital e o Processo do manifesto (`CenarioDeTreinamento.processo`). Rota que pede
outro identificador (`etapa_id`, `recurso_id`, `convocacao_id`, …) reprova com "a rota ‹nome› pede
‹parâmetro›, que o Guia ainda não resolve no cenário". A primeira leva acrescenta a resolução que
precisar, com o nome da Etapa ou do objeto declarado no passo (spec, *Edge Cases*).

**Por quê.** Das rotas da gestão, 133 pedem só `edital_id`; o demonstrativo (R-011) precisa só dele. Um
resolvedor genérico de todos os parâmetros seria escrito antes de saber quais tutoriais o usam.

## R-007 — A conferência do rótulo: texto visível do HTML devolvido

**Decisão.** A tela é pedida pelo cliente de teste, como a pessoa do papel (R-004), com as
configurações de produção (R-005). Não alcançar = resposta diferente de 200, ou redirecionamento para
a identificação (FR-10712). Alcançada, o texto visível é o de **`<main id="conteudo">`**, lido por
um `HTMLParser`: sem `<script>`, `<style>`, `<svg>` e `<template>`, sem o que tem `hidden` ou a
classe `oculto`, **sem a linha `.passo-a-passo` do Guia**, com as entidades desfeitas e os espaços
colapsados, **mais** o `value` de `<input type="submit|button">`. *Revisão do code review do #671
(achado 1): a primeira versão lia o HTML inteiro — o `<title>`, a barra, o botão escondido "Recolher
a barra lateral" e a própria linha do Guia, que traz o título do tutorial —, e um tutorial podia se
satisfazer sozinho.* O rótulo é procurado nesse texto como substring, com a grafia exata
(maiúsculas e acentos contam), depois de colapsar os espaços dele também.

**Por quê.** É a leitura que os testes dos cenários já fazem no HTML ("a página é conferida no HTML, e
não só no contexto", `test_centro_nos_cenarios`). Grafia exata porque a pessoa procura o que está
escrito; "Publicar" e "publicar" são o mesmo botão para ela, mas a diferença é sinal de que o texto
mudou.

**O que ela não prova**, e o plano diz por quê: o rótulo estar na tela não diz que o passo ensina a
tarefa certa, nem na ordem certa. Isso é a leitura da equipe (FR-10742, FR-10743) e a pergunta 4 da
seção "Operação e ajuda" das specs que mudam a tela.

## R-008 — Um cenário por caso, parametrizado por tutorial

**Decisão.** A conferência é um teste parametrizado por tutorial do catálogo: cada caso monta **um**
cenário (`tests.fixtures.treinamento.carregar`) e percorre os passos. Com o catálogo vazio, o
parâmetro é vazio e o teste não roda caso nenhum (FR-10718).

**Por quê.** Dois cenários no mesmo banco colidem (`test_centro_nos_cenarios`, cabeçalho), e o caso
transacional já é a unidade dos testes dos cenários. O custo é o de montar um cenário por tutorial; a
tarefa da conferência mede o do demonstrativo (R-011) e o registra no `quickstart`.

## R-009 — Busca e filtro em memória, sem consulta

**Decisão.** A página lê o catálogo da release (relido só quando o arquivo muda, como `notas()` das
Novidades), filtra por configuração do ambiente (FR-10714) e aplica, em memória, `?q=` e `?papel=`. A
busca compara palavra a palavra, depois de tirar acento (NFKD sem marcas combinantes) e maiúscula: o
tutorial aparece se **todas** as palavras de `q` estiverem no título, no resumo ou nas palavras de
busca. O filtro é por chave de papel; papel desconhecido cai em "todos", sem 404 (como o filtro
inválido das Novidades).

**Por quê.** Zero consulta além da moldura (SC-4503) e nenhum script (UX-2401). "Mudar data" acha
"mudar uma data" porque as duas palavras estão nas palavras de busca, e não por ordem nem por frase
exata.

## R-010 — A entrada na barra e o teste da moldura

**Decisão.** `Secao("Guia do GPS", "interface:guia", AJUDA, ha_tutorial_disponivel, "i-guia")`, entre
"Arquivo de configuração" e "Novidades". O predicado não usa o ator: responde se o catálogo da release
tem tutorial disponível com as configurações deste ambiente — sem consulta (FR-10720, `D-005`). O ícone
`i-guia` entra no sprite do `base.html` (cada seção tem o seu, FR-1731 da `076`).

**Consequência a tratar.** `tests/interface/test_shell_da_gestao.py::test_cada_item_tem_icone_decorativo_e_nome_acessivel`
exige que a barra mostre **toda** seção do `SECOES`; com o catálogo vazio, o Guia não aparece. O teste
passa a injetar um tutorial de teste (a fixture do catálogo, R-012) — e não a excluir o Guia da
lista, que deixaria o ícone dele sem conferência.

**A página com o catálogo vazio**, pedida pelo endereço, responde 200 dizendo que o Guia ainda não tem
tutoriais neste ambiente: sem 404 (não entra no inventário de negativas da `033`) e sem link na barra.

## R-011 — O demonstrativo: um percurso real do C08, só na suíte

**Decisão.** `backend/tests/guia/tutoriais_de_teste.toml` traz o tutorial que prova os guardiões num
percurso de verdade: **decidir um recurso e acompanhar a decisão**, no cenário C08 (resultado
preliminar e recursos), com **dois papéis e três telas**:

| Passo | Quem | Tela |
|---|---|---|
| 1 | Julgador de recursos | Minhas atividades (`interface:minhas-etapas`) |
| 2 | Julgador de recursos | Recursos do Edital (`interface:recursos`) |
| 3 | Presidência | Centro do Edital (`interface:detalhe`) |

Os rótulos são lidos das telas renderizadas no C08 durante a implementação, e não escritos aqui. O
arquivo **não** é o catálogo da release: é carregado só pela fixture (R-012), e a suíte confere que o
catálogo da release não tem nenhum dos seus identificadores.

Ao lado do caso verde, um caso por reprovação (FR-10710 a FR-10716): o mesmo tutorial com a rota
trocada, o papel inventado, um rótulo com uma letra a mais, o cenário inexistente, uma âncora inexistente,
uma configuração desligada em produção (`VERIFICACAO_POR_VIDEO`), o passo 3 declarado para o Julgador (que
não vê o rótulo da presidência no Centro) — e, para a dependência não declarada, um passo que cita um
rótulo que só aparece com uma configuração desligada em produção. A candidata é a peça do kit de
divulgação (`KIT_DE_DIVULGACAO_PECA`, em `interface:kit-de-divulgacao`, com o Edital do C08): ligada na
suíte, desligada em produção, e lida pela tela ao montar as famílias; a implementação confirma o rótulo e o
papel que alcança a tela. `VERIFICACAO_POR_VIDEO` não serve aqui: só desabilita um campo da composição, e
não fecha rota nem tira rótulo do C08. Cada caso confere a mensagem (FR-10717).

**Por quê o C08.** É o cenário que os testes do Centro, de Minhas atividades e da MA-2 já exercitam com
esses papéis, e o recurso é tarefa da leva 2 do GUIA-2 (*Dependências* da spec) — de modo que o
demonstrativo é um percurso que a equipe de fato fará, e não um teste sintético de uma tela só.
**O demonstrativo não é tutorial**: não é revisado pela equipe, não entra na release e não ensina; ele
mostra que a presença dos rótulos detecta a desatualização. Que a instrução ensina a tarefa certa
continua sendo a leitura da equipe.

## R-012 — A fixture do catálogo e a ajuda contextual

**Decisão.** `guia.catalogo.ARQUIVO` é trocado por `monkeypatch` (como `catalogo.ARQUIVO` das Novidades
em `tests/interface/test_novidades.py`). A troca é uma função em `tests/fixtures/guia.py`
(`usar_o_demonstrativo(monkeypatch)`), e a fixture `catalogo_de_teste` que a chama fica no `conftest.py`
de cada pasta que a usa — `tests/guia/` e `tests/interface/` —, pela regra de `tests/fixtures/`
("funções aqui, fixture no `conftest.py` da pasta"). *Achado C3 do analyze: só em `tests/guia/conftest.py`,
o teste da moldura, em `tests/interface/`, não a alcançaria.*

A linha da ajuda contextual é uma tag `{% passo_a_passo %}` em `interface/templatetags/interface_extras.py`,
que lê `request.resolver_match.view_name` **e os `kwargs`** (o processador de contexto `request` já está ligado) e devolve
o parcial `_passo_a_passo.html` com até três tutoriais disponíveis que citam a rota (FR-10730). A tag é
posta **uma vez por tela**, no bloco escolhido pela preferência da FR-10732, nos dezesseis templates que
têm bloco recolhido de ajuda hoje (o inventário é a tarefa). Um guardião lê os templates e recusa tela
com bloco e sem a tag, ou com a tag duas vezes; e confere que o número de blocos recolhidos de ajuda não
muda (SC-4504). **Parcial de bloco** (`_como_preencher_o_marco.html`, incluído por mais de uma tela)
conta como da tela que o inclui: a tag vai no parcial, dentro do bloco, e conta uma vez para cada tela
que o inclui. O guardião segue os `{% include %}` de cada template de tela e recusa a tela que fique com
a tag duas vezes — no parcial e no bloco próprio dela, por exemplo (achado C6 do analyze).

## R-013 — O vocabulário: as expressões das Novidades, fora da marca

**Decisão.** O guardião de vocabulário (FR-10706, FR-10741) aplica ao texto do tutorial, **depois de
retirar o que está entre « »**, as duas expressões de `tests/novidades/test_catalogo.py` — `JARGAO` e
`PALAVRAS_DO_SISTEMA` —, importadas, e não copiadas. Nome de pessoa: o texto não pode conter o
`username` de nenhum ator `treino.*` nem nome de candidato do gerador (FR-10706).

**Limites** (FR-10741): título até 80 caracteres; resumo até 300; até dez passos; texto do passo até 400;
até cinco palavras de busca, cada uma até 40.

## R-014 — O que o `/speckit-analyze` de 21/12 apontou

Corrigidos na spec, no plano e nas tarefas: **C1** (alto) — a renderização "como em produção" fechava a
entrada da suíte; ver R-005. **C2** — o caso da dependência não declarada não nomeava a tela; ver R-011.
**C3** — a fixture do catálogo não alcançava `tests/interface/`; ver R-012. **C4** — o caso-limite da
rota com identificador prometia mais do que o plano resolve; a spec agora diz o que a GUIA-1 resolve.
**C5** — a FR-10716 não admitia as exceções de infraestrutura; agora as nomeia. **C6** — o parcial de
bloco; ver R-012.

Registrados, sem mudança: **C7** — a FR-10722 ("não ler os papéis") e a FR-10724 ("Abrir a tela" só a
quem alcança) não se contradizem: a primeira é sobre **quais tutoriais** a página mostra, e a segunda,
sobre um link dentro deles, pela regra da barra. **C8** — SC-4505 e SC-4506 não têm tarefa nesta
entrega: medem a primeira leva (GUIA-2), com pessoas.

## R-015 — O que o code review do #671 apontou

Corrigidos no próprio PR, sem merge:

1. **O tutorial se satisfazia sozinho** (importante): a conferência lia o HTML inteiro. Agora lê só o
   conteúdo da tela (R-007), e o demonstrativo prova que um rótulo que só está na barra, num botão
   escondido ou na linha do Guia reprova.
2. **Uma rota, várias telas** (importante, latente): as seis etapas da composição são
   `interface:compor-etapa`. O passo declara `parametros` (`etapa = "cronograma"`), a tag e o catálogo
   casam a rota **e** os `kwargs`, e o parcial do marco, que o fragmento do htmx também desenha, diz a
   rota da página (`rota="interface:compor-etapa" etapa="classificacao"`). Um passo numa rota assim
   sem o parâmetro reprova na conferência, que não sabe montar o endereço.
3. **Reprovações sem caso**: a âncora inexistente e a rota que existe e não é da gestão ganharam caso; o
   guardião da ajuda contextual passou a seguir os `include` (R-012).
4. **O demonstrativo se contrabandeava renomeado**: a recusa compara também o título, os passos
   normalizados e o conjunto de telas. É ela que continua depois do primeiro tutorial; o "nasce vazio"
   sai no GUIA-2.
5. **O aviso de demonstração aparecia "como em produção"**: a substituição passou a valer só para a
   entrada (R-005).
6. **O valor de produção dependia do teste de boot**: as chaves do ambiente mínimo se prendem à
   infraestrutura (R-005).
7. **O critério de "bloco de ajuda"** ficou escrito no guardião: o bloco de ajuda da tela, que se repete
   com o mesmo título em várias telas; os que respondem uma pergunta própria ("Onde encontro as outras
   operações?", "O que é a ocupação?") ficam fora. A conferência "fora de laço" olha a tela com os
   parciais incluídos.
8. **Um C08 só para provar o redirecionamento**: o caso usa um Edital qualquer, porque tudo é recusado
   antes de ler o Edital.
9. **O id aceitava uma quebra de linha no fim**: `fullmatch`. O cenário passa pelo mesmo `_texto` que
   normaliza os espaços, e por isso não tem o defeito.

## R-016 — A segunda revisão do #671

Corrigidos no próprio PR: **o parâmetro que a rota não tem** passa a reprovar nas referências (antes,
o passo ficava verde e o link nunca aparecia); **a recusa do demonstrativo** exige duas assinaturas
iguais, e a das telas vai junto com os rótulos — um tutorial de verdade sobre recursos usa as mesmas três
telas e passa; e a mensagem diz quais coincidiram. E os nits: o parâmetro ausente não casa o valor
"None"; a leitura junta inline sem espaço e separa bloco e `<br>`; o botão escondido não conta; o valor
que o conversor da rota recusa vira reprovação, e não erro; a guarda do aviso confere o status; o
docstring da substituição diz que teste guarda o nome `contexto_identidade`; e o guia de curadoria diz
como escrever o passo de navegação pela barra.
