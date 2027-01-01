# Inventário das negativas de `interface/views.py` — T003

**Método**: varredura de AST de `backend/processo_seletivo/interface/views.py`, em 18/09/2026. Cada
`raise Http404` foi localizado, a função que o contém foi identificada pela árvore, e a classificação
saiu do **`if` que guarda o `raise`** — não da leitura da definição da função, que é o que produziu os
três erros de medição anteriores.

**Nenhuma repartição prévia foi assumida.** Nem "4 e 71", nem "5 e 70". O que está abaixo foi contado.

## O que a varredura contou

| Medida | Valor |
|---|---|
| `raise Http404` | **75** |
| Funções distintas que os contêm | **59** |
| Dessas, que recebem `request` | **53** |

## A repartição, que é o que esta tarefa existe para produzir

| Classe | Quantos | Esta feature toca? |
|---|---|---|
| Propagação de 404 que o **domínio** declarou, depois de a porta já ter autorizado | **23** | não |
| **Escopo institucional ∪ objeto inexistente** — indistinguíveis porque a consulta filtra por escopo | **22** | não — é a invariante que a `FR-487` fixa |
| **Objeto inexistente** puro | **17** | não |
| **Recusa de autorização** | **11** | **sim — é a superfície** |
| Estado do agregado, não autorização | **1** | não |
| Não autenticado | **1** | não |

### As 11 recusas de autorização, e onde elas moram

**Quatro** são as portas que `spec.md` e `plan.md` já nomeiam:

| Linha | Porta | O que pergunta |
|---|---|---|
| 3611 | `_processo_para_gerir` | base composta |
| 3848 | `_etapa_para_distribuir` | base composta — **e escopo no mesmo `if`** |
| 4818 | `_edital_para_classificar` | base composta **ou** auditoria, conforme o modo |
| 6126 | `_etapa_para_auditar` | base composta **ou** auditoria |

**Sete não estão descritas em lugar nenhum dos artefatos** — e é sobre elas que a `T004` para:

| Linha | Função | O que recusa | Onde a decisão mora |
|---|---|---|---|
| 331 | `criar_edital` | capacidade `edital:criar`, nomeada | na view |
| 1011 | `anexo_do_rascunho` | conjunto de **três** capacidades, cada uma suficiente | na view |
| 1269 | `reaproveitar` | capacidade `edital:elaborar`, nomeada | na view |
| 3395 | `supervisao` | **base composta** — `pode_supervisionar` devolve literalmente `pode_gerir_comissao` | na view |
| 6269 | `minha_etapa` | **base composta** — alocação na Etapa **ou** gestão da comissão | na view |
| 4401 | `inscricao_da_mesa` | vínculo de **Atribuição** | em `avaliacoes/application/mesa.py::_autorizar` |
| 4624 | `documento_da_mesa` | vínculo de **Atribuição** | idem |

**As duas portas já corretas não aparecem nesta lista, e é o esperado**: `_edital_para_publicar` e
`_peca_para_julgar` recusam por capacidade com **403**, não com `Http404`. Os `raise Http404` que elas
contêm (5834 e 6459) são escopo institucional, e ficam como estão.

`_ato_para_publicar` (5841) também não aparece: ela não recebe ator e busca o ato dentro de um Edital
já autorizado. O 404 dela é objeto inexistente, como `research.md` já dizia.

## As sete, uma a uma — por que não são descuido

Nenhuma delas improvisou por falta de cuidado. **Cada uma justifica o 404 no próprio comentário**, e
três invocam doutrina de spec anterior:

- `criar_edital`: *"distinguir 'não existe' de 'você não pode' diria a quem não alcança que o Processo
  existe"*.
- `anexo_do_rascunho`: *"A recusa é 404, e não 403: dizer 'existe, mas você não pode' já entregaria
  que existe"*.
- `supervisao`: *"Tudo o que o ator não alcança responde a mesma coisa que um Processo inexistente
  responderia"* — e cita requisito e critério da `022` por identificador.
- `minha_etapa`: *"A mesma resposta para Etapa não alocada, de outro Processo ou de outro escopo: a
  existência não é enumerável por quem não tem acesso"*.
- `mesa._autorizar`: *"Inscrição de outro avaliador, alocação removida, escopo divergente ou inscrição
  que não existe: uma resposta só"*.

**Três delas misturam escopo e autorização na mesma resposta de propósito** — `supervisao`,
`minha_etapa` e `mesa._autorizar` —, que é a mesma estrutura que a `FR-488` manda separar na porta da
distribuição. Separá-las é trabalho da mesma natureza, e não está em tarefa nenhuma.

**E `mesa._autorizar` tem um argumento próprio a favor do 404 uniforme**: o que ela esconde é a
inscrição **de outro avaliador**. Distinguir ali aproxima o oráculo de enumeração que a `R-8` do
`research.md` reconhece como legítimo no canal do candidato.

## O veredito da T004

**A superfície medida é maior do que a que os artefatos descrevem.** A `spec.md` diz, em *Assumptions*,
que *"se o inventário encontrar recusa de autorização fora das portas já identificadas, o tamanho da
feature mudou — e isso é conversa de escopo com quem governa o backlog, não decisão de quem
implementa."*

Ele encontrou **sete**.

**A decisão, de 2026-09-18, foi manter o escopo nas quatro portas.** Ela é de quem governa o backlog,
e não de quem implementa. O que a decisão pesou:

- **Nenhuma das sete é descuido**, e três citam doutrina de spec anterior por identificador.
  Corrigi-las contradiria a `022` — o que é conversa de spec, não de implementação.
- **Três misturam escopo e vínculo na mesma resposta.** Cada uma é o mesmo trabalho que a `FR-488`
  manda fazer na porta da distribuição, e nenhuma tem tarefa que o descreva.
- **`mesa._autorizar` tem argumento próprio a favor do 404 uniforme**, e ele não é fraco.

**O que muda nos artefatos, e só isso:** a `SC-165` passa a se recortar às portas desta feature — o
mesmo recorte que a `FR-476` já praticava, e pela mesma razão. A `T030` fecha sem código, entregando
este registro. As sete ficam aqui, nomeadas, para a spec que as tratar.

---

## A tabela inteira — as 75, e a âncora do detector

Esta tabela é o registro de que trata a `T038`. O detector não a lê por número de linha, que muda a
cada edição: ele refaz a varredura e compara o conjunto de pares **(função, classe)**. Um
`raise Http404` novo numa função que já está aqui não acorda ninguém; **um numa função que não está
reprova**, e obrigar quem o escreveu a classificá-lo é o ponto.

| Linha | Função | Recebe o ator | É uma das seis portas | Classe | Por quê |
|---|---|---|---|---|---|
| 337 | `criar_edital` | sim | não | recusa de autorização | capacidade `edital:criar`, nomeada · **fora dos seis helpers** |
| 939 | `anexos_acao` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo; fora de escopo e inexistente caem no mesmo `is None` |
| 978 | `anexos_acao` | sim | não | objeto inexistente | ação de formulário desconhecida |
| 1015 | `anexo_do_rascunho` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 1017 | `anexo_do_rascunho` | sim | não | recusa de autorização | a regra da `112` (`rascunho:ler`) desde 26/12; até ali, o conjunto `LEITURA_DO_RASCUNHO` — três capacidades, cada uma suficiente · **fora dos seis helpers** |
| 1020 | `anexo_do_rascunho` | sim | não | objeto inexistente | anexo inexistente dentro de Edital já autorizado |
| 1033 | `compor_etapa` | sim | não | objeto inexistente | chave de etapa fora do vocabulário da rota |
| 1036 | `compor_etapa` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 1264 | `reaproveitar` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 1275 | `reaproveitar` | sim | não | recusa de autorização | capacidade `edital:elaborar`, nomeada · **fora dos seis helpers** |
| 1280 | `reaproveitar` | sim | não | estado do agregado | situação do Edital, não autorização |
| 1742 | `fragmento_documento` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 1795 | `_edital_do_fragmento` | sim | não | não autenticado | fragmento HTMX não redireciona para identificar-se |
| 1798 | `_edital_do_fragmento` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 2085 | `fragmento_etapa` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 2161 | `fragmento_retificacao_linha_do_quadro` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 2164 | `fragmento_retificacao_linha_do_quadro` | sim | não | objeto inexistente | Edital sem versão base — ausência de conteúdo |
| 2667 | `fragmento_retificacao_criterio` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo, e o Edital sem versão base não tem conteúdo — mesma porta da linha do quadro (048) |
| 2646 | `fragmento_retificacao_modalidade` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo, e o Edital sem versão base não tem conteúdo — mesma porta da linha do quadro (048) |
| 2200 | `fragmento_remover` | sim | não | objeto inexistente | alvo de remoção fora do formato da rota |
| 2239 | `_edital_com_previa` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 2343 | `detalhe` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 2496 | `praticar_ato` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo; e ato de vocabulário desconhecido |
| 2711 | `retificar` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 2874 | `_retificacao_do_ator` | sim | não | escopo institucional ∪ inexistente | `_retificacao_do_ator` filtra por `edital__institution_scope` |
| 3112 | `praticar_ato_retificacao` | sim | não | objeto inexistente | ato de vocabulário desconhecido |
| 3365 | `auditoria` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo |
| 3425 | `_processo_do_ator` | sim | não | escopo institucional ∪ inexistente | `_processo_do_ator` filtra por `institution_scope` |
| 3501 | `supervisao` | sim | não | recusa de autorização | base composta — `pode_supervisionar` **é** `pode_gerir_comissao` · **fora dos seis helpers** |
| 3523 | `praticar_ato_processo` | sim | não | objeto inexistente | ato de vocabulário desconhecido |
| 3652 | `exportar_matriculas` | sim | não | escopo institucional ∪ inexistente | consulta filtra por escopo; a autorização vem depois, por `require_permission` (403) · **acrescentada pela `031`, e detectada pela `T038`** |
| 75 | `pagina` (`views_da_equipe`, 250) | sim | não | propagação de 404 do domínio | 404 que o domínio declarou, depois de a porta já ter autorizado; era `comissao` e `alocacoes` |
| 4106 | `_etapa_para_distribuir` | sim | sim | recusa de autorização | **porta `_etapa_para_distribuir`** — base composta **e escopo no mesmo `if`** (FR-488) |
| 4116 | `_etapa_para_distribuir` | sim | sim | objeto inexistente | Etapa fora do conteúdo vigente |
| 4166 | `impedimentos` | sim | não | propagação de 404 do domínio | idem |
| 4236 | `reabrir_avaliacao` | sim | não | propagação de 404 do domínio | idem |
| 4271 | `consolidar_resultados` | sim | não | propagação de 404 do domínio | idem |
| 4303 | `consolidar_resultados` | sim | não | propagação de 404 do domínio | idem |
| 4372 | `registrar_ocorrencia` | sim | não | propagação de 404 do domínio | idem |
| 4450 | `remover_atribuicao` | sim | não | propagação de 404 do domínio | idem |
| 4551 | `distribuicao` | sim | não | propagação de 404 do domínio | idem |
| 4648 | `_mesa_do_avaliador` | sim | não | escopo institucional ∪ inexistente | consulta filtra por `institution_scope` |
| 4663 | `inscricao_da_mesa` | sim | não | recusa de autorização | vínculo de **Atribuição**, decidido em `mesa._autorizar` e propagado como 404 · **fora dos seis helpers e fora de `views.py`** |
| 4825 | `_registrar_avaliacao` | sim | não | propagação de 404 do domínio | idem |
| 4886 | `documento_da_mesa` | sim | não | recusa de autorização | idem — `mesa._autorizar` · **fora dos seis helpers e fora de `views.py`** |
| 5083 | `_edital_para_classificar` | sim | sim | escopo institucional ∪ inexistente | **porta `_edital_para_classificar`** — consulta filtra por escopo |
| 5112 | `ordenacao` | sim | não | propagação de 404 do domínio | idem |
| 5287 | `_perfil_do_marco` | não | não | objeto inexistente | marco sem Perfil no conteúdo publicado |
| 5318 | `emitir_ordenacao` | sim | não | propagação de 404 do domínio | idem |
| 5381 | `emitir_ordenacao` | sim | não | propagação de 404 do domínio | idem |
| 8999 | `_pagina_da_lista` | sim | não | propagação de 404 do domínio | **acrescentada pela `273`** — a página da lista, que saiu de `ordenacao` para servir também à recusa de `emitir_ordenacao`, sob a mesma porta. Substitui a `_conferir_a_ordenacao` da `229`, que saiu com a conferência separada |
| 9715 | `_pagina_de_quem_avanca` | sim | não | propagação de 404 do domínio | **acrescentada pela `273`** — a página de quem avança, que saiu de `corte` para servir também à recusa de `emitir_corte_view`, sob a mesma porta |
| 12512 | `_email_como_chega` | sim | não | referência ∪ inexistente | **acrescentada pela `231`** — a prévia do e-mail na conferência de convocar, com um número de mensagem que a conferência não tem. Fica atrás da porta do ato (`_edital_para_classificar`) |
| 5403 | `corte_historico` | sim | não | objeto inexistente | corte inexistente dentro de Edital já autorizado |
| 5471 | `_identidade_ou_404` | não | não | objeto inexistente | identificador que não é UUID |
| 5507 | `corte` | sim | não | propagação de 404 do domínio | idem |
| 5878 | `atestar_view` | sim | não | objeto inexistente | inscrição inexistente — a porta vem depois, na linha seguinte |
| 5944 | `_instante_ou_none` | não | não | objeto inexistente | instante que não se analisa |
| 6004 | `emitir_corte_view` | sim | não | propagação de 404 do domínio | idem |
| 6036 | `continuar_corte_view` | sim | não | propagação de 404 do domínio | idem |
| 6049 | `ato_de_ordenacao` | sim | não | objeto inexistente | ato inexistente dentro de Edital já autorizado |
| 9764 | `percurso_da_inscricao` | sim | não | objeto inexistente | **acrescentada pela `230`** — rascunho, inscrição de outro Edital ou que não existe, dentro de Edital já autorizado; a falta de base é a recusa explicada |
| 6124 | `_edital_para_publicar` | sim | sim | escopo institucional ∪ inexistente | **porta `_edital_para_publicar`** — consulta filtra por escopo; a recusa por capacidade dela já é 403 |
| 6131 | `_ato_para_publicar` | não | não | objeto inexistente | `_ato_para_publicar` não recebe ator: não é porta |
| 6181 | `_renderizar_previa` | sim | não | propagação de 404 do domínio | idem |
| 6256 | `publicar_resultado` | sim | não | propagação de 404 do domínio | idem |
| 6417 | `_etapa_para_auditar` | sim | sim | escopo institucional ∪ inexistente | **porta `_etapa_para_auditar`** — consulta filtra por escopo |
| 6426 | `_etapa_para_auditar` | sim | sim | recusa de autorização | **porta `_etapa_para_auditar`** — base composta **ou** auditoria |
| 6557 | `minha_etapa` | sim | não | escopo institucional ∪ inexistente | consulta filtra por `institution_scope` |
| 6563 | `minha_etapa` | sim | não | recusa de autorização | base composta — alocação **ou** gestão · **fora dos seis helpers** |
| 6575 | `minha_etapa` | sim | não | objeto inexistente | Etapa fora do conteúdo vigente |
| 6714 | `recursos_do_edital` | sim | não | escopo institucional ∪ inexistente | `obter_edital` filtra por escopo; a autorização vem depois, por `require_permission` (403) |
| 6753 | `_peca_para_julgar` | sim | sim | escopo institucional ∪ inexistente | **porta `_peca_para_julgar`** — escopo; a capacidade vem depois, por `require_permission` (403) |
| 7013 | `sorteio` | sim | não | propagação de 404 do domínio | idem |
| 7120 | `publicar_relacao_do_sorteio` | sim | não | propagação de 404 do domínio | idem |
| 7176 | `observar_ocorrencia_do_sorteio` | sim | não | propagação de 404 do domínio | idem |
| 7211 | `realizar_sorteio` | sim | não | propagação de 404 do domínio | idem |
| 7243 | `anular_o_sorteio` | sim | não | propagação de 404 do domínio | idem |
| 5105 | `_recorte_pedido` | sim | não | objeto inexistente | **acrescentada pela `034`** — `?lista=` que não corresponde a Modalidade alguma do Perfil (`FR-499`). Recorte inexistente e recorte vazio são coisas diferentes: confundi-los esconde erro de digitação, e a `FR-492a` fez da ordem vazia um estado legítimo justamente para que a distinção exista. Não é escopo nem autorização — a porta do Edital já filtrou os dois antes |
| 1961 | `fragmento_perfil_duplicado` | sim | não | objeto inexistente | **acrescentada pela `043`** — pedido sem o parâmetro `edital`: não há Edital de que duplicar. O escopo vem **depois**, por `_edital_do_fragmento` (404, como a tela), e a autorização por `pode_compor`, que responde **403** — quem alcança o Edital e não o compõe já sabe que ele existe (`043`, R-006) |
| 6587 | `convocacao` | sim | não | objeto inexistente | **acrescentada pelo passo 0 da ordem de 27/09** — o 404 é o de `_recorte_pedido`, que a tela passou a usar no lugar de `_identidade_ou_404`: `?lista=` que não corresponde a Modalidade alguma do Perfil respondia 200, com a tela vazia de um recorte que não existe (`034`, `FR-499`; `doc/achado-convocacao-nao-normaliza-o-recorte.md`). A porta do Edital já filtrou escopo e autorização antes |
| 10152 | `convocacao_da_pessoa` | sim | não | objeto inexistente | **acrescentada pela `216`** — a convocação que não é do Edital e do marco do endereço. A porta do Edital já filtrou escopo e autorização antes, e a do Perfil da alocação é a mesma da tela da convocação |
| 6664 | `convocacao_historico` | sim | não | objeto inexistente | idem, **só quando não há série gravada** para a identidade pedida: a série antiga continua acessível depois de uma Retificação que remova a Modalidade, como o `ocupacao-historico` com o marco removido |
| 6714 | `convocar_view` | sim | não | objeto inexistente | idem — o comando, que o formulário antigo alcança sem passar pela tela, como na emissão da ordem |
| 7305 | `_marco_para_conduzir` | sim | sim | escopo institucional ∪ inexistente | **acrescentada pela `049`** — **porta `_marco_para_conduzir`**: a consulta filtra por `institution_scope`; a autorização vem depois, por `require_authorization_base`, com as bases das duas famílias — classificar ou auditar, **ou** publicar resultado (`FR-830`) |
| 7331 | `_marco_do_edital` | sim | não | objeto inexistente | **acrescentada pela `049`** — marco que a norma vigente não publica: removido por Retificação, ou identificador de nada. Os atos do marco removido continuam nas telas de histórico. A porta já filtrou escopo e autorização antes |
| 7453 | `gesto_do_marco` | sim | não | objeto inexistente | **acrescentada pela `049`** — operação fora de `ordenar`, `cortar`, `apurar` e `publicar`. As portas do ato unitário — `_edital_para_classificar` e `_edital_para_publicar` — decidem escopo e autorização logo depois (`FR-829`) |
| 9731 | `autoridades` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `060`** — autoridade de outra unidade, ou identificador de nada, ao corrigir ou encerrar: o comando procura só no escopo do ator, e os dois casos caem no mesmo `not_found` (`FR-1122`). A autorização vem antes, por `require_authorization_base` com a permissão `autoridade:gerir`, que responde **403** e nomeia o que falta |
| 62 | `_edital_para_relatar` | sim | sim | escopo institucional ∪ inexistente | **acrescentada pela `099`**, em `interface/relatorio.py` — a porta do relatório do Edital: a consulta filtra por `institution_scope`, e Edital de outra unidade cai no mesmo 404 do inexistente. A autorização vem depois, por `require_authorization_base` com as bases da gestão da comissão — gestão do escopo ou presidência do Processo —, e responde **403** nomeando o que falta |
| 10451 | `fragmento_conferir_referencia` | sim | não | objeto inexistente | **acrescentada pela `116`** — a conferência do concurso sob demanda (FR-3645): `edital` ou `marco` que não são identificador, `prefixo` que não é o de campo do método, ou Edital sem versão vigente na tela do sorteio. Nenhum deles consulta a Caixa. O escopo vem pelas portas das duas telas de origem — `_edital_do_fragmento` (404, como a composição) e `_edital_para_classificar` (404 de escopo, e a recusa explicada da base) —, e a capacidade de compor por `pode_compor`, que responde **403**, como na duplicação da `043` |
| 14257 | `fragmento_leitura_do_sorteio` | sim | não | objeto inexistente | **acrescentada pela `207`** — a leitura do sorteio enquanto se preenche (FR-11113): `edital` que não é identificador, ou `prefixo` que não é o de campo do método. Não grava e não consulta a Caixa. O escopo vem por `_edital_do_fragmento`, a porta dos demais fragmentos da composição |
| 45 | `visao_do_sistema` | sim | não | objeto inexistente | **acrescentada pela `105`**, em `interface/documentacao.py` — arquivo fora da lista literal do manual, por decisão da `105`: o registro de mudanças da pasta e qualquer caminho que saia dela. Não há recusa de autorização: toda identidade da gestão lê o manual, e quem não tem identidade é levado à identificação |
| 351 | `revogar` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `107`**, em `interface/acessos.py` — o vínculo a revogar: a consulta filtra pelo papel de Administrador de acessos, e vínculo de outro papel cai no mesmo 404 do inexistente (desde a `254`, só o nível institucional revoga por vínculo). A autorização vem antes, por `require_authorization_base` com a permissão de conceder e revogar do nível, que responde **403** e nomeia o que falta |
| 538 | `_ato_sobre_a_pessoa` | sim | não | objeto inexistente | **acrescentada pelo incremento 2 da `107`**, em `interface/acessos.py` — a suspensão e a reativação: o identificador da rota não é de pessoa institucional nenhuma. Não há escopo de unidade, porque a suspensão é global; a autorização vem antes, por `require_authorization_base` com a permissão de administrar os acessos das unidades, que responde **403** e nomeia o que falta |
| 555 | `pessoa_na_unidade` | sim | não | objeto inexistente | **acrescentada pela `249`**, em `interface/acessos.py`: a pessoa que não consta na unidade — nem papel, nem comissão, nem suspensão — responde como inexistente, para a página não servir de sonda. A autorização vem antes, por `require_authorization_base`, com **403** |
| 611 | `_ato_na_unidade` | sim | não | objeto inexistente | **acrescentada pela `249`**: a suspensão na unidade e a reversão, com a mesma porta e a mesma recusa da linha acima |
| 540 | `papeis_da_pessoa` | sim | não | objeto inexistente | **acrescentada pela `254`**, em `interface/acessos.py`: o identificador que não é de pessoa institucional. A autorização vem antes, por `require_authorization_base`, com **403** |
| 174 | `_processo_do_endereco` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `259`**, em `interface/acessos.py`: o Processo em que o papel vale, vindo de `?processo=`. O de outra unidade é indistinguível do inexistente. A autorização vem antes, por `require_authorization_base`, com **403** |
| 47 | `abrir_video` | sim | não | objeto inexistente ∪ escopo institucional | **acrescentada pela `166`**, em `interface/verificacao.py` — abrir o vídeo da verificação na Mesa: o membro sem alocação na Etapa, sem a Atribuição ativa da inscrição, ou a inscrição sem vídeo vigente. É a composição da Mesa da `012` (`pode_avaliar_inscricao`), que responde como inexistente a tudo o que o ator não alcança, inclusive à presidência sem Atribuição (FR-7129); o Edital de outra unidade cai antes, em `_mesa_do_avaliador` |
| 57 | `video` | sim | não | objeto inexistente ∪ escopo institucional | **acrescentada pela `166`**, em `interface/verificacao.py` — os bytes de uma abertura: a abertura que não é desta sessão, desta pessoa e deste vídeo, ou a autorização da Mesa que deixou de valer. Sem sessão também é 404, e não a identificação: o pedido é do `<video>`, que não segue redirecionamento de página |
| 99 | `encaminhar` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `166`**, em `interface/verificacao.py` — o encaminhamento à entrevista ao vivo: a porta é `_etapa_para_distribuir`, a mesma da consolidação, que filtra o Edital por `institution_scope` e responde **403** nomeando a gestão da comissão; o 404 próprio é a Etapa que deixou de estar no conteúdo vigente entre a tela e o ato |
| 174 | `_unidade_ou_404` | sim | não | objeto inexistente | **acrescentada pela `110`**, em `interface/unidades.py` — a ficha, a edição, a desativação e a reativação de uma unidade: o código da rota não é de unidade registrada. Não há escopo de unidade, porque o registro é institucional; a autorização vem antes, por `require_authorization_base` com a permissão de administrar o registro de unidades, que responde **403** e nomeia o que falta |
| 110 | `_edital_do_kit` | sim | sim | escopo institucional ∪ inexistente | **acrescentada pela `111`**, em `interface/kit_de_divulgacao.py` — a porta do kit de divulgação: a consulta filtra por `institution_scope`, e Edital de outra unidade cai no mesmo 404 do inexistente. A autorização vem depois, por `require_authorization_base` com a base `material:gerar`, e responde **403** nomeando o que falta; Edital não publicado responde **409**, como o relatório da `099` |
| 469 | `exportar` | sim | não | objeto inexistente | **acrescentada pela `111`**, em `interface/kit_de_divulgacao.py` — formato de exportação fora da lista (`md`, `txt`, `png`, `svg`): a rota recebe o formato como texto, e o que não é formato é "não encontrado" antes da porta. O incremento B acrescenta a peça pedida que não existe neste acesso — chave desligada, host local ou PNG sem o rasterizador —, também "não encontrado", como diz o contrato; o motivo está na tela. A `119` não acrescenta 404 aqui: a escolha fora da lista é **400** e o template não liberado é **409**, por `DomainError` |
| 355 | `previa` | sim | não | objeto inexistente | **acrescentada pela `111`**, incremento B, em `interface/kit_de_divulgacao.py` — a prévia da peça que não existe neste acesso: chave desligada, host local, sem rasterizador, sem material ou peça recusada. A imagem não tem onde dizer o motivo; a tela que a pede o diz. A porta vem antes, por `_edital_do_kit`. A `119` acrescenta, no mesmo `raise` da peça recusada, a escolha de família, variante, imagem ou formato fora da lista e o template não liberado ou em versão divergente |
| 8263 | `_exigir_alcance_da_conferencia` | não | não | escopo institucional ∪ inexistente | **acrescentada pela `115`** — a condução da convocação lida por quem só confere: o membro alocado à conferência de outro Perfil recebe o mesmo 404 do recorte inexistente, porque a alocação restrita a um Perfil não alcança os outros (`FR-3599`). Quem não tem base nenhuma já foi recusado antes, por `_edital_para_classificar`, que responde **403** |
| 8516 | `_convocacao_para_conferir` | sim | sim | escopo institucional ∪ inexistente | **acrescentada pela `115`** — **porta dos documentos da convocação**: a consulta filtra o Edital por `institution_scope` e a convocação pelo Edital; o Perfil fora da alocação cai no mesmo 404 (`FR-3599`). A autorização é o predicado único da conferência, e quem está no escopo sem base nenhuma recebe **403** por `require_authorization_base`, nomeando o que falta (`FR-3595`) |
| 8618 | `documento_da_convocacao` | sim | não | objeto inexistente | **acrescentada pela `115`** — a apresentação que não é da chamada desta convocação. A porta `_convocacao_para_conferir` decide escopo e autorização antes |
| 8685 | `conferir_documento_view` | sim | não | objeto inexistente | **acrescentada pela `115`** — o item que não é da lista desta chamada, e a recusa de inexistente que o serviço de conferência devolve. A porta `_convocacao_para_conferir` decide escopo e autorização antes |
| 192 | `edital` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `117`**, em `interface/views_formalizacao.py` — a página do setor que formaliza: o Perfil pedido no recorte que não está no alcance da designação. A porta é o predicado único `pode_acessar` (`formalizacao/domain/autorizacao.py`), que filtra o Edital por `institution_scope` e responde **404** pela recusa do domínio para Edital de outra unidade, inexistente ou sem designação vigente do ator, e **403** nomeando o papel Formalização a quem não o tem (`FR-3666`) |
| 330 | `_perfil_pedido` | sim | não | objeto inexistente | **acrescentada pela `218`**, em `interface/views_formalizacao.py` — o Perfil pedido no recorte do setor que não está no alcance da designação, para a página do Edital, a da pessoa e a verificação. A porta `pode_acessar` decide escopo, papel e designação antes (`FR-3666`) |
| 460 | `pessoa` | sim | não | objeto inexistente | **acrescentada pela `218`**, em `interface/views_formalizacao.py` — a página de uma pessoa para o setor: a que não está apta, a de Perfil fora da designação e a inexistente respondem igual (FR-12230). A porta `pode_acessar` decide antes |
| 251 | `documento` | sim | não | objeto inexistente | **acrescentada pela `117`**, em `interface/views_formalizacao.py` — o arquivo de uma pessoa que não está apta, de Perfil fora da designação, ou o documento que não é do conjunto definido dela: indistinguível do inexistente (`FR-3666`). A origem fora de `apresentacao`/`documento` também. A porta `pode_acessar` decide escopo, papel e designação antes |
| 454 | `_edital_da_definicao` | sim | sim | escopo institucional ∪ inexistente | **acrescentada pela `117`**, em `interface/views_formalizacao.py` — a porta da definição dos documentos para a formalização: a consulta filtra o Edital por `institution_scope`, e o de outra unidade cai no mesmo 404 do inexistente. A autorização vem depois, por `require_authorization_base` com as bases de gerir a comissão e de auditar, e responde **403** nomeando o que falta — o setor da formalização está entre os recusados (matriz da `117`) |
| 717 | `revogar_designacao` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `117`**, em `interface/acessos.py` — a designação para a formalização de outra unidade ou inexistente: o serviço a procura com o filtro de `institution_scope` do Edital, e a recusa vem como 404. A capacidade `acesso:gerir` é conferida antes, por `_ator_do_nivel`, que responde **403** |
| 614 | `designar_na_definicao` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela revisão de 12/11 da `117`** (a presidência também designa), em `interface/views_formalizacao.py` — a designação pela presidência, na seção "Quem acessa os documentos": o Edital de outra unidade ou inexistente. O serviço `designar.edital_da_unidade` filtra o Edital por `institution_scope` e só depois pergunta `pode_designar`, que responde **403** nomeando as duas bases, `acesso:gerir` e a presidência deste Processo (FR-6707) |
| 643 | `revogar_na_definicao` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela revisão de 12/11 da `117`** (a presidência também designa), em `interface/views_formalizacao.py` — a revogação pela presidência: a designação de outra unidade, inexistente, **ou de outro Edital** que não o da tela. O serviço `designar.revogar` filtra por `institution_scope` e pelo Edital, e a recusa vem como 404; sem base, **403** pelo mesmo `pode_designar` (FR-6707) |
| 39 | `centro_do_edital` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `136`**, em `interface/centro_do_edital.py` — o Centro de Controle do Edital, ao lado do detalhe: a mesma porta `obter_edital`, que filtra por escopo, e o mesmo 404 do detalhe para o Edital de outra unidade ou inexistente. Não há recusa de autorização: quem abre o detalhe abre o Centro, e cada ato continua recusado na tela dele. **Desde a `138`, a função não responde 404**: é o redirecionamento para a página do Edital, sem porta própria, e a página de destino aplica a porta do detalhe |
| 4019 | `pagina_anterior` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `138`** — a página anterior do Edital, por um ciclo: o detalhe de antes, com a mesma porta `obter_edital` da página do Edital, que filtra por escopo, e o mesmo 404 para o Edital de outra unidade ou inexistente. Não há recusa de autorização |
| 3644 | `fragmento_criterio_de_avaliacao` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `146`** — a linha nova do barema no cartão da Etapa: a mesma porta `obter_edital` do `fragmento_etapa`, que filtra por escopo, e o mesmo 404 para o Edital de outra unidade ou inexistente. Não há recusa de autorização própria: a gravação da etapa confere `edital:elaborar` |
| 3783 | `fragmento_retificacao_criterio_de_avaliacao` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `146`** — o critério do barema a acrescentar por Retificação: `obter_edital` filtra por escopo, e o Edital sem versão base não tem conteúdo — mesma porta do critério de desempate (048) |
| 3982 | `fragmento_retificacao_periodos_do_resultado` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `185`** — os períodos da publicação própria a informar por Retificação: `obter_edital` filtra por escopo, e o Edital sem versão base não tem conteúdo — mesma porta do critério do barema (146) |
| 9981 | `cartao_do_documento_da_convocacao` | sim | não | objeto inexistente | **acrescentada pela `157`** — o cartão relido de um item que não está entre os pedidos desta chamada. A porta `_convocacao_para_conferir` decide escopo e autorização antes |
| 7516 | `documentos_da_mesa` | sim | não | vínculo de **Atribuição** | **acrescentada pela `157`** — a lista de documentos da inscrição, relida pelo visualizador: a mesma recusa de `inscricao_da_mesa`, pela porta da Mesa |
| 9924 | `pedir_aviso_de_pendencia_view` | sim | não | objeto inexistente | **acrescentada pela `157`** — o pedido de aviso de uma pessoa: a recusa de inexistente do comando do aviso. A porta `_convocacao_para_conferir` decide escopo e autorização antes |
| 12001 | `requerimento_para_assinar` | sim | não | objeto inexistente | **acrescentada pela `242`** — a pessoa que não deve a assinatura do responsável, ou ainda não enviou o Requerimento. A porta `_convocacao_para_conferir` decide escopo e autorização antes |
| 12561 | `registrar_recebimento_view` | sim | não | objeto inexistente | **acrescentada pela `217`** — o recebimento de documento que não é da lista desta chamada: a recusa de inexistente do comando. A porta `_convocacao_para_conferir` decide escopo e autorização antes |
| 60 | `_inexistente` | sim | não | objeto inexistente | **acrescentada pela `167`**, em `interface/agenda_da_etapa.py` — a agenda da Etapa: a pessoa ou o horário que a rota nomeia e não existe, ou o 404 que o domínio declarou. A porta é `_etapa_para_distribuir`, que decide escopo e autorização antes |
| 6279 | `conferir_identidade` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `180`** — a conferência de identidade de uma inscrição enviada: a view não tem `raise Http404` próprio, e propaga o `not_found` de `inscricoes/application/consulta.py::identidade_para_conferencia`, que é a porta do dossiê (`inscricao_para_consulta`) na mesma ordem — inscrição inexistente ou de Edital de outra unidade, e o rascunho, que não tem o que conferir. A autorização vem antes, por `require_permission` com `inscricao:consultar`, e responde **403**, como o dossiê; o motivo vazio é recusa do ato (422), e não negativa |
| 94 | `_porteiro` | sim | não | escopo institucional ∪ inexistente ∪ estado do agregado | **acrescentada pela `183`**, em `interface/importacao.py` — importar arquivo de configuração: `obter_edital` filtra por escopo; sem `edital:elaborar`, fora da elaboração, com o Processo encerrado ou com o rascunho já preenchido, a rota responde como inexistente — a mesma pergunta que decide se o cartão "Como começar este Edital" oferece a importação, de modo que a URL digitada não alcança o que a tela não ofereceu |
| 320 | `importar_confirmar` | sim | não | estado do agregado | **acrescentada pela `183`** — a confirmação da importação: o porteiro acima decide escopo, autorização e estado antes; o 404 próprio é a recusa do comando que não é revisão obsoleta nem rascunho preenchido (esses dois têm tela própria, de reconferir e de conflito, 409) |
| 404 | `importacao_conferir_item` | sim | não | recusa de autorização ∪ estado do agregado ∪ objeto inexistente | **acrescentada pela `183`** — marcar um item do painel "Da importação" como conferido: o comando exige `edital:elaborar` e o Edital em elaboração, e o item tem de existir no evento da importação; quem só lê vê o painel sem o botão, e o POST forjado recebe a mesma resposta de inexistente |
| 451 | `arquivo_de_configuracao_baixar` | sim | não | objeto inexistente | **acrescentada pela `183`** — os arquivos da skill oficial: lista literal (`editais/importacao/pacote.py::baixaveis`), como a Documentação da `105`; o nome fora da lista é inexistente. Não há escopo: nada ali é dado de Edital |
| 75 | `_peca_para_instruir` | sim | sim | escopo institucional ∪ inexistente | **acrescentada pela `197`**, em `interface/instrucao_do_recurso.py` — a porta da tela de instrução do recurso e do envio do ato: a consulta filtra o recurso por `institution_scope`, e recurso de outra unidade cai no mesmo 404 do inexistente. A autorização vem depois, por `require_authorization_base` com as bases da gestão da comissão, e responde **403** nomeando o que falta; a permissão de julgar não é exigida e não basta |
| 92 | `_edital_para_instruir` | sim | sim | escopo institucional ∪ inexistente | **acrescentada pela `197`**, no mesmo módulo — a porta da lista dos recursos a instruir: a mesma gramática, sobre o Edital |
| 68 | `_destino` | sim | não | escopo institucional ∪ inexistente ∪ estado do agregado | **classificada pela `201`**, em `interface/modelos_de_edital.py`, que entrou na varredura com ela — a porta do Edital de destino da biblioteca de modelos (188): `obter_edital` filtra por escopo; sem `edital:elaborar` ou fora da elaboração, o mesmo 404, porque oferecer o que o comando recusaria é pior do que não oferecer. Era da `188` e escapava da varredura, que tinha lista literal de módulos |
| 212 | `aplicar` | sim | não | escopo institucional ∪ inexistente | **classificada pela `201`** — a aplicação de modelo da instituição (188) sem Edital de destino no formulário: o POST forjado recebe o 404 da porta `_destino` |
| 525 | `aplicar_referencia` | sim | não | escopo institucional ∪ inexistente | **acrescentada pela `201`** — a aplicação de modelo do GPS sem Edital de destino no formulário, como a da `188`. A chave inexistente, retirada ou cujo arquivo não confere responde pelo `not_found` do domínio (`modelos_de_referencia.obter`), e não por `Http404`; a falta de `edital:elaborar` e de `modelo:curar` é a recusa explicada (403) |
| 35 | `exigir_a_leitura` | não | não | recusa de autorização — existência de ato não publicado | **acrescentada pela `112`**, em `interface/porta_do_nao_publicado.py` — o Edital sem Publicação para quem não tem `rascunho:ler`, `auditoria:consultar` nem vínculo na comissão do Processo. **É 404 de propósito** (FR-3517 da `112`): a recusa explicada diria que ele existe. Quem sabe que ele existe e não o lê recebe a recusa explicada, por `require_authorization_base` |
| 60 | `process_view` | sim | não | recusa de autorização — existência de ato não publicado | **acrescentada pela `112`**, no mesmo módulo — a Retificação não publicada para quem não tem `rascunho:ler` (FR-3505 da `112`), e o Processo sem nenhum Edital que a pessoa conheça e sem vínculo (FR-3513 da `112`). Vale antes da view, em toda rota da gestão que recebe um dos três identificadores |
| 130 | `_edital_para_exportar` | sim | não | escopo institucional ∪ inexistente ∪ estado do agregado | **acrescentada pela `255`**, em `interface/edital_exportado.py` — exportar a configuração do Edital: `obter_edital` filtra por escopo; sem `edital:elaborar`, ou com o Edital fora de publicado e encerrado, a rota responde como inexistente — a mesma pergunta que decide se a página do Edital oferece a exportação (`pode_exportar`), de modo que a URL digitada não alcança o que a página não ofereceu. A conferência e a confirmação da importação passam pelo `_porteiro` da `183` |

---

## O que aconteceu depois da medição

**Os números acima são do dia da medição, 18/09/2026, e o arquivo não os reescreve** — ele
acrescenta. A repartição é o registro de uma leitura; apagá-la para manter o total em dia faria
perder justamente o que ela serve para explicar.

O que mudou desde então, e por quê:

| | |
|---|---|
| **75 → 72** | as quatro portas desta feature deixaram de decidir autorização com `raise Http404`: a decisão passou a `require_authorization_base`, e três dos pontos sumiram com ela. O de `_etapa_para_distribuir` não sumiu — ele **se dividiu**, e o que restou é o do escopo (`FR-488`) |
| **72 → 73** | a `031` acrescentou `exportar_matriculas` |
| **+3 funções** | a `049` acrescentou a tela do marco: a porta `_marco_para_conduzir`, o marco fora da norma vigente e a operação inexistente. O recorte que a confirmação traz e o marco já não tem **não** é 404 — é recusa nomeada no desfecho, e nada é praticado nele; o que nem identidade é cai no `_identidade_ou_404` de sempre |
| **+1 função** | a `060` acrescentou a tela das autoridades da unidade: a autoridade de outra unidade ou inexistente, ao corrigir ou encerrar |
| **+1 função** | a `099` acrescentou a porta do relatório do Edital, em módulo de view próprio: só o Edital inexistente ou de outra unidade |
| **+2 funções** | a `107` acrescentou a revogação de acesso, em módulo de view próprio — só o vínculo inexistente ou de outro escopo —, e, no incremento 2, a suspensão e a reativação de pessoa — só o identificador que não é de pessoa |
| **+4 funções** | a `115` acrescentou os documentos da convocação: a porta `_convocacao_para_conferir`, o alcance por Perfil de quem só confere na condução, a apresentação que não é da chamada e o item que não é da lista |
| **+4 funções** | a `117` acrescentou a entrega documental à formalização, em módulo de view próprio e em `acessos.py`: o Perfil fora do alcance na página do setor, o documento que não é do conjunto de uma pessoa apta do alcance, a porta da definição na condução e a designação de outra unidade. A porta do setor é o predicado `pode_acessar`, que responde 404 pela recusa do domínio, e não por `Http404` |
| **+0 funções** | a `120` acrescentou um `raise Http404 from` em `convocar_view`, que já estava registrada: a convocação que a correção nomeia e que não é do recorte nem da inscrição do formulário é referência fora do escopo do ato, como o recorte que `_recorte_pedido` já recusa ali. A falta de base continua a recusa explicada |
| **+3 funções** | a `157` acrescentou a conferência com o documento à vista: o cartão relido de um item, a lista de documentos da Mesa relida e o pedido de aviso de uma pessoa. As três passam pelas portas de hoje — `_convocacao_para_conferir` e a da Mesa — antes de qualquer `raise Http404` |
| **+0 funções** | a `192` acrescentou os comunicados do Edital, em módulo de view próprio (`interface/comunicados.py`), na varredura. **Nenhum `raise Http404`**: como os avisos, as recusas são `DomainError`. Fora do escopo, rascunho de outro Edital, número inexistente e a chave `COMUNICADOS_DO_EDITAL` desligada respondem o `not_found` de sempre (404, FR-9414, FR-9481); no escopo, sem a capacidade de elaborar nem a de publicar nem a presidência, a recusa explicada, por `require_authorization_base` (403). No portal, o número inexistente e o identificador de rascunho respondem 404 (FR-9416) |
| **+0 funções** | a `194` acrescentou a suspensão e a retomada das inscrições, em módulo de view próprio (`interface/suspensao.py`), na varredura. **Nenhum `raise Http404`**: fora do escopo e com a chave `SUSPENSAO_DAS_INSCRICOES` desligada, o `not_found` de sempre (404, FR-9681, FR-9692); no escopo, sem a capacidade `inscricoes:suspender`, a recusa explicada, por `require_authorization_base` (403). No portal, o número de suspensão ou de retomada inexistente responde 404 |
| **+3 funções** | a `201` pôs `interface/modelos_de_edital.py` na varredura: a biblioteca de modelos da `188` tinha duas negativas — a porta `_destino` e a aplicação sem destino — que a lista literal de módulos deixava passar caladas, e a `201` acrescentou a terceira, a aplicação de modelo do GPS sem destino. A chave de modelo do GPS inexistente responde pelo `not_found` do domínio |
| **+2 funções** | a `112` acrescentou a porta do não publicado, em módulo próprio (`interface/porta_do_nao_publicado.py`), na varredura: 404 a quem não sabe que o Edital, a Retificação ou o Processo existe. É a única classe de autorização que responde 404 por decisão escrita, ao lado das sete de 18/09 |
| **+2 funções** | a `197` acrescentou a tela própria de instrução do recurso, em módulo de view próprio (`interface/instrucao_do_recurso.py`), na varredura: a porta do recurso e a da lista do Edital. Nas duas, 404 só para o inexistente ou de outra unidade, e a falta de base é a recusa explicada (403). A rota do envio mudou de módulo e de porta, e não de endereço |
| **+1 função** | a `229` tirou de `emitir_ordenacao` a conferência, que agora é `_conferir_a_ordenacao` e também a abre quando a recusa volta a ela. É a mesma propagação do 404 do domínio, sob a mesma porta (linhas do `emitir_ordenacao` acima) |
| **0** | a `273` trocou `_conferir_a_ordenacao` por `_pagina_da_lista`: a página da lista virou a conferência dela. É a mesma propagação do 404 do domínio, sob a mesma porta |
| **+1 função** | a `273` tirou de `corte` a página, que agora é `_pagina_de_quem_avanca` e também responde à recusa do envio. É a mesma propagação do 404 do domínio, sob a mesma porta |
| **+1 função** | a `230` acrescentou `percurso_da_inscricao`, o percurso de uma pessoa: objeto inexistente — rascunho, inscrição de outro Edital ou que não existe, dentro de Edital já autorizado. A falta de base é a recusa explicada da porta da classificação |
| **+1 função** | a `255` acrescentou a exportação do Edital, em módulo de view próprio (`interface/edital_exportado.py`), na varredura: a porta `_edital_para_exportar`. As telas de conferir e importar o arquivo exportado não têm negativa própria: usam a porta da importação da `183` |

**A linha da `031` é o detector funcionando, e na primeira oportunidade real.** Ela não veio desta
feature: entrou pela `main`, no merge, e a `T038` reprovou a suíte pedindo que fosse classificada.
Ela está **certa** — a consulta filtra por escopo, e a autorização vai por `require_permission`, que
responde 403 —, e é exatamente por isso que o caso importa: o detector não julga a gramática, ele
obriga alguém a olhar. Uma porta com a gramática antiga teria entrado do mesmo jeito, e a diferença
é que agora alguém teria de dizer isso por escrito.
