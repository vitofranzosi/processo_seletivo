# Achados da composição — COMP-1

*18/12/2026, revistos em 20/12/2026 com a v3 dos [protótipos](prototipos-composicao.html). Encontrados
ao montar os modelos de etapa e os mapas com os campos reais do GPS.*

**São registro, e não escopo.** Nenhum deles entra na COMP-2 sem decisão do usuário. Ficam separados
do [roteiro da validação](roteiro-validacao-composicao.md) para não se misturarem com o que a equipe
vai observar.

**Nenhum modelo pediu campo que não existe.** Os sete modelos se montam com os campos de hoje. O que
segue é o que os Editais dizem e o GPS não representa (lacuna normativa ou funcional), ou uma decisão
que a construção vai exigir.

## Lacunas normativas — o que os Editais publicam e o GPS não tem regra para aplicar

| # | Achado | Evidência | Modelos |
|---|---|---|---|
| C-1 | **A nota da banca não pode ser a média dos examinadores.** Uma Etapa com pontuação e mais de uma avaliação por inscrição não tem Resultado, porque o GPS não combina notas. Na entrevista e na prova didática, a banca precisa lançar uma nota só. Se os Editais publicam a média, falta uma regra de combinação. É questão de norma, e não de campo | `resultados/domain/regra.py`, `REGRA_DE_COMBINACAO_AUSENTE`; o "Como preencher" da Etapa | entrevista, prova didática, prova objetiva |
| C-4 | **Na verificação, quem falta: o padrão do cartão diverge da leitura do 90/2026.** O cartão nasce em "O mesmo efeito", isto é, deixa de concorrer pela reserva. No 90/2026, a falta indefere, e só o indeferido pelo fenótipo segue na ampla (itens 4.10 e 4.11). Uma leitura possível é que quem falta é eliminado. **Na v3, o modelo não usa o padrão**: os dois efeitos vêm sem resposta, para confirmar. A divergência continua valendo para a Etapa criada em branco | Edital 90/2026; FR-7004 da `164` | heteroidentificação |
| C-5 | **Os Editais não dizem o número de pareceres da verificação** no trecho lido: dizem "de maneira unânime pela CLVA". Por isso o 3 da v3 é sugestão em azul, e não valor fixo | Editais 90/2026 e 173/2025 | heteroidentificação |

## Lacunas funcionais — o que os Editais fazem e o GPS não oferece

| # | Achado | Evidência | Modelos |
|---|---|---|---|
| C-2 | **O sorteio do tema da aula não tem campo**, e "sorteio" já nomeia, no GPS, a ordem por sorteio do marco | `_marco.html`, "Por sorteio" | prova didática |
| C-7 | **As faixas qualitativas da ficha de entrevista não têm campo.** O 146/2025 pontua cada critério como "Fraca / Boa / Ótima", com intervalos de pontos. Cabe como texto em "Exigências e observações". Não bloqueia | Edital 146/2025, Anexo IV | entrevista |
| C-13 | **A prova objetiva dos Editais tem peças que o GPS não tem**: gabarito publicado, recurso contra o gabarito, leitura óptica do cartão-resposta e local de prova. No GPS, o recurso é contra o resultado do marco ou da Etapa, e a comissão lança a nota | Editais 46/2026 e 33/2026 | prova objetiva |

## Decisões que a construção vai pedir

| # | Achado | Evidência |
|---|---|---|
| C-12 | **A confirmação explícita pede ao GPS o que ele não tem.** A decisão de 20/12, depois da v2, foi esta: o modelo sugere o que tem valor inicial razoável, e só exige confirmação explícita das decisões que eliminam o candidato ou o tiram da reserva. Na v3, essas decisões são "Elimina quem ficar abaixo da nota mínima?" e os dois efeitos da Etapa restrita. Para construir, faltam três coisas. **(1) Um estado "não respondido".** A caixa "Eliminatória" não distingue "não elimina" de "não respondi"; o protótipo a troca por uma pergunta Sim/Não, só quando a Etapa vem de um modelo. Os efeitos nascem com o padrão da FR-7001 e da FR-7004 da `164`, que a Etapa vinda de modelo deixaria de usar. **(2) Um lugar onde a falta de resposta impede.** Pode impedir gravar a Etapa ou submeter o Edital, e a spec decide. **(3) Uma exceção à FR-9037 da `188`**, que proíbe a revisão contextual dos Modelos de Edital de acrescentar regra à publicação. Esta é outra funcionalidade, mas o padrão seria o mesmo | `_etapa.html`; spec `164`; spec `188` |
| C-14 | **O mapa usa a jornada fora do lugar dela.** A `jornada()` da `094` calcula a partir de um marco selecionado, dentro da prévia da classificação. O mapa precisa dela sem seleção, com todos os pontos como contexto, e para todos os Perfis. É requisito de construção, e não regra nova | `classificacao/domain/jornada.py`; `interface/previa_da_classificacao.py` |
| C-15 | **"Modelo de etapa" e "Modelo de Edital" querem dizer coisas diferentes.** O Modelo de Edital (`188`) é uma versão publicada, curada por alguém, e o Edital derivado guarda de qual partiu. O modelo de etapa é um ponto de partida fixo, sem curador, e não fica gravado. Se a lista "Revise nesta Etapa" precisar sobreviver à gravação, como o banner da `188` sobrevive, a Etapa terá de guardar que partiu de um modelo. Isso não cria tipo de Etapa, mas é registro novo | spec `188`, FR-9033 e FR-9035 |
| C-16 | **Não existe uma fonte única de "publicações do Edital".** O mapa lê seis atos de cinco lugares: a relação das inscrições (`148`), a agenda (`167`), as publicações próprias da Etapa (`185`), o marco e a declaração de recurso dele, e a publicação das convocações (`149`). Cada um tem fonte própria, e o mapa precisa ler todas | specs `148`, `149`, `167`, `185` |
| C-17 | **A confirmação tem de acompanhar o que a pessoa muda.** Este é um requisito para a COMP-2, decidido junto com a aprovação da v3 (20/12). No protótipo, só os campos críticos que o modelo abre vêm sem resposta. Imagine que a pessoa troca o alcance de "Todas as inscrições" para "Só as inscrições destas Modalidades", ou a forma de concluir: os efeitos que aparecem nascem com o padrão do cartão (FR-7001 e FR-7004 da `164`), sem pedir confirmação. Na construção, todo campo que elimina o candidato ou o tira da reserva, e que a configuração escolhida passa a mostrar, também pede confirmação | protótipo v3; spec `164` |
| C-8 | **O Evento da Etapa não se cria no cartão hoje.** As publicações próprias já oferecem "Novo Evento neste Cronograma" (D-009 da `185`). A v2 propõe o mesmo para o Evento da Etapa. Está resolvido no protótipo, mas é mudança de comportamento, e precisa de spec | `_etapa.html`; `_papel_da_publicacao_propria.html` |

## Linguagem

| # | Achado | Evidência |
|---|---|---|
| C-3 | **O GPS adverte o nome que o modelo levaria.** Na publicação, a Etapa restrita cujo nome usa "heteroidentificação", "fenótipo" ou "aferição" recebe advertência, porque o candidato lê o nome no acompanhamento. O modelo se chama "Heteroidentificação", e a Etapa abre como "Verificação da autodeclaração" | `validation.py`, `TERMOS_TECNICOS_DO_CANDIDATO`; FR-7336 da `171` |
| C-11 | **A amostra é quase toda do Cefor.** Nenhum Edital dela traz prova didática nem diz "análise curricular", que nos Editais é "Prova de Títulos". A prova didática **fica** como modelo, por decisão de 20/12: o GPS pode servir a outras unidades, e o usuário já relatou uma necessidade de convocação para provas didáticas | 27 PDFs em `~/Downloads` |

## Resolvidos no protótipo

- **C-6.** O "Documento que comprova" do barema só lista documentos do passo Inscrição, que vem
  depois. A v2 traz os critérios sem documento, e a lista de revisão não o cobra. O achado A7 da
  auditoria continua aberto.
- **C-9.** O W7 da auditoria punha ajuda dentro do cartão, contra a FR-428 da `030`. Desde a v1, a
  escolha do modelo fica fora do cartão.
