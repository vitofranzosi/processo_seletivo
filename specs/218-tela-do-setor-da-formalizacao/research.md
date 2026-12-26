# Research: A tela do setor da formalização (218)

O que se conferiu no código, em `2e4eab76a`, antes de planejar.

## R-001 — De onde vem cada situação

**Decisão**: um módulo novo, `formalizacao/application/situacao.py`, recebe as pessoas de `conjunto.aptos` e os registros de
`conjunto.exportacoes_do_edital` e devolve as quatro situações. `passagem.py`, a página, a atividade e a lista de Editais leem
dele.

**Por quê**: hoje a *disponibilizada* da passagem e a *última exportação* da página são duas leituras do mesmo registro. Uma
terceira, na atividade, divergiria. O registro da exportação já traz o que a regra pede: as pessoas incluídas e, por documento,
a origem e o identificador do objeto (`models.py`, `ExportacaoDeFormalizacao.documentos`).

**Alternativa recusada**: comparar a definição vigente com a do pacote. É mais curta, e erra nos dois sentidos: acusa quem não
apresentou o documento novo e cala o documento que ficou conforme depois.

## R-002 — Identificador do objeto, e não o hash

**Decisão**: um documento já saiu quando o par *(origem, id)* está num pacote que incluiu a pessoa.

**Por quê**: muita gente envia o mesmo PDF como identidade e como CPF. Pelo hash, o CPF acrescentado depois passaria por já
exportado. O erro oposto, de um documento da inscrição que passa a sair pelo item da convocação que o aproveita, apenas repete
um arquivo que o setor já tem.

## R-003 — Por que a pessoa deixou de ser apta

**Decisão**: lido na hora, da chamada mais recente: a renúncia à espera de registro vem primeiro; depois, o desfecho vigente que
não inclui; e, sem desfecho, *nova convocação, ainda sem resultado*. O texto é o rótulo do desfecho, e nunca o fundamento, que
é da comissão e pode trazer dado pessoal.

**Achado**: `a_espera` recebe só ids, e `aptos` já a consulta para os candidatos. As saídas precisam dela para outras pessoas,
o que custa uma consulta a mais, fixa.

## R-004 — A atividade de cada designação

**Achado**: `_providencias_da_formalizacao` (`interface/andamento.py`) emite uma providência por causa, com a contagem do
Edital, e a marca *sua* se existir qualquer designação do ator. `atividades.da_base` filtra pela marca.

**Decisão**: a `Passagem` guarda as pendentes *a exportar* por Perfil. A providência da causa se parte em duas quando a
designação cobre só uma parte: a da pessoa, com link, e a dos demais, sem. O Centro soma as duas. O bloco da Conclusão, que
procura a providência da causa pela chave, fica com a primeira.

**O ato é o mesmo texto**, sem número: `providencias.agrupar` já separa por *sua*.

## R-005 — Onde a entrada decide o destino

**Achado**: três portas chamam `reverse("interface:lista")` quando não há destino pedido: a entrada por credencial
(`entrada_institucional.entrar`), a redirecionada (`views.entrar_institucional`) e o seletor de demonstração
(`views.identificar`). 

**Decisão**: uma função, `views_formalizacao.destino_da_entrada`, chamada pelas três. Sem a capacidade do papel, ela não faz
consulta nenhuma.

## R-006 — O leitor ao lado

**Achado**: `visualizador.js` lê só atributos `data-` e serve à Mesa e à conferência. Para uma tela sem formulário, basta o
painel, `data-abrir-documento` nos links e `data-foco-ao-fechar`. O arquivo do setor hoje responde sem `X-Frame-Options`
próprio, e produção manda `DENY`: a moldura ficaria em branco. É preciso `SAMEORIGIN` na resposta e a recusa pequena da `157`
(`_recusa_no_painel`), pedida por `?painel=1`.

## R-007 — A volta depois do download

**Achado**: a resposta de um anexo não dispara evento na página. O padrão conhecido é o cookie que chega com os cabeçalhos do
arquivo.

**Decisão**: `gps_pacote=<id da exportação>`, legível pelo script, um minuto, só no caminho `/gestao/formalizacao/`. O script
apaga o anterior ao enviar, espera o novo e volta para `data-volta` com `?pacote=<id>`. A lista confere autor, Edital e alcance
antes de dizer qualquer coisa. O identificador é opaco (FR-3703 da `117`).

**Duas abas**: o cookie é o mesmo nome nas duas. O formulário leva um número da vez, e o cookie o devolve: `‹vez›.‹id›`. Cada
aba só reconhece a sua.

## R-008 — O Requerimento é do Edital

**Achado**: `requerimentos.domain.disponibilidade.momento_declarado(conteudo)` diz se o conteúdo o pede. A definição e a página
já leem todas as versões publicadas (`definir._conteudos`). `formalizacao` já importa `requerimentos.models` desde a `208`.

**Decisão**: vale a versão mais recente.

## R-009 — A presidência e o Edital publicado

**Achado**: a presidência é `MembroComissao` ativo com a função de presidente; `responsaveis.py` já a lê para o Centro, com mais
custo do que esta tela precisa. A página pública do Edital é `portal:selecao`, e abre depois de encerrado e de cancelado.

## R-010 — O que os guardiões cobram

- `test_folha_estatica`: a lista de quem usa cada folha é literal. `formalizacao_edital.html` e `formalizacao_pessoa.html` entram
  em `quadro-do-atendimento.css`; a segunda, em `visualizador.css`.
- `test_vocabulario_da_formalizacao`: a lista de telas é literal, e cobra regras da folha pelo nome do seletor.
- `test_plural_dos_templates`, o inventário das negativas e a classe sem regra na folha.
- A CSP recusa estilo e script embutidos.
