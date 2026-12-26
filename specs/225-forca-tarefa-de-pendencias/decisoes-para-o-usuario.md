# Decisões que dependem do usuário

26/12/2026. **As decisões 1, 2, 3 e 17 foram aprovadas pelo usuário no mesmo dia**, pelas recomendações, e estão implementadas. **A 28 ficou em (a), todos**; o limite saiu da entrega ([`226`](../226-verificacao-de-quem-o-corte-alcancou/spec.md)). **A 30 foi aprovada em (b)** e está implementada. O resto não foi implementado. Em cada linha, a recomendação e o que muda com cada escolha.

## Bloco 1 — Só dependem de um "sim" (as specs já estão escritas)

| # | Decisão | Recomendação | Se sim | Se não |
|---|---|---|---|---|
| 1 | **Lembrete automático ao convocado** (`213`, sete perguntas) | Aceitar as recomendações da spec: às 9h, dois dias antes; até 12 h antes do vencimento; nenhum em prazo menor que dois dias; ligado junto com os avisos | Menos vaga perdida por esquecimento | Continua dependendo de a pessoa lembrar. É o primeiro e-mail sem gesto humano, e por isso a pergunta é sua |
| 2 | **Desfazer não atendimento registrado por engano** (`212`, cinco perguntas) | Aceitar: quem registrou pode rever, com motivo e trilha, sem limite de tempo, e com ciência se a vaga já foi ocupada | O erro tem conserto | O engano de um clique tira a vaga de alguém para sempre |
| 3 | **Quem lê, na gestão, o que não foi publicado** (`112`, quatro perguntas) | Aceitar: elaboração, revisão, homologação, publicação e gestão leem; a comissão sabe que o Edital existe, sem ler | O papel Comunicação pode ser dado a alguém | Hoje qualquer pessoa da unidade lê rascunho |

## Bloco 2 — Regra de negócio

| # | Problema | Alternativas | Recomendação e impacto |
|---|---|---|---|
| 4 | **Presidente suspenso continua contando como presidência** | (a) manter; (b) a pessoa suspensa deixa de contar, e a condução passa ao Gestor | **(b)**. Sem ela a comissão para, e nenhuma tela diz. Muda quem conduz, por isso é sua |
| 5 | **Corrigir de imediato um campo que uma Retificação futura também altera** | (a) compor sobre o que está em vigor e reaplicar a futura; (b) manter e só avisar antes; (c) quem compõe escolhe | **(b) agora**, que a força-tarefa implementa como aviso. A (a) só se o caso aparecer |
| 6 | **Combinar notas de dois avaliadores** | média; média sem extremos; terceira leitura acima de uma diferença | **Média aritmética, com duas casas, publicada no Edital**. Sem regra, prova com dupla correção não se publica no GPS |
| 7 | **Sorteio: conferir a data da extração contra o concurso** | (a) só mostrar, como hoje; (b) avisar quando o dia não tem extração ou o concurso não bate; (c) recusar | **(b)**. Hoje um Edital publica com extração em dia sem sorteio, se ninguém ler |
| 8 | **Concurso da Loteria que a Caixa não realiza** | (a) Retificação e relação nova, como hoje; (b) passar ao seguinte quando a Caixa já tiver concurso maior, com confirmação da presidência | **(b)**. O Edital promete a substituição, e o sistema não a cumpre |
| 9 | **Sorteio condicionado** ("só se houver mais inscritos que vagas") | (a) o sistema sorteia sempre, e o texto se adapta; (b) modelar a condição | **(a)**. O resultado é o mesmo, e a (b) custa muito |
| 10 | **Frase do Edital sobre empate**: "esse número não é ultrapassado" não diz qual número | (a) manter; (b) dizer a posição, contando os suplentes | **(b)**, só nos próximos Editais. É texto do ato, por isso é sua |
| 11 | **Passagem da vaga entre cotas antes da ampla** (`158`) e **reversão por saldo** (`155`) | oito perguntas e uma | Responder com o Cefor à mão: a ordem entre as cotas é norma. Na reversão por saldo há também um defeito antigo, achado agora: quem está habilitado atrás de um eliminado pode perder a vaga reservada ([registro](../../doc/achado-janela-encolhida-na-reversao-por-saldo.md)). Até lá, em Edital que reverte por saldo, **confira à mão quem ocupa a cota** antes de reapurar |
| 12 | **Marco de classificação esquecido na publicação** | (a) cancelar e republicar, como hoje; (b) admitir marco novo por Retificação enquanto nada foi classificado | **(a)** por ora: a (b) muda o que o Edital prometeu |
| 13 | **Recuperar acesso ou trocar o e-mail do cadastro** (planilha do TMD) | (a) atendimento humano; (b) código no telefone; (c) conferência pela comissão com documento | **(c)**. O telefone não é provado hoje, e CPF com nascimento permitiria tomar a conta de outra pessoa |
| 14 | **Nome social e identidade de gênero** | spec própria, no comprovante, nas listas e no resultado | Fazer, depois de a equipe acadêmica dizer o que precisa. Atravessa todas as publicações |
| 15 | **Assistente na release** | (A) sempre com a biblioteca; (B) por variável; (C) edição à mão | **(A)**, a menor mudança, **se** o piloto for rodar em servidor. Se não, nada |
| 16 | **Nome com letra fora do alfabeto da fonte** (`ẽ`, `ĩ`, `ũ`, `ỹ`, de nomes guaranis; `ł`, `ş`) sai com `?` no comprovante e nos documentos | (a) ampliar a fonte, em spec própria; (b) trocar pela letra mais próxima; (c) deixar | **(a)**, sem urgência. É o nome da pessoa em documento oficial, e o Ifes tem cota para indígenas. Pede congelar o compositor atual, porque o comprovante se recompõe a cada leitura |
| 17 | **Dois modelos do GPS trazem verificação que não tira ninguém da reserva.** Em "ingresso por sorteio com reserva" e "ingresso por títulos com reserva", as Etapas de PPI e PcD vêm depois da Etapa que o corte alimenta; pela regra da `164`, o indeferido ali continua contando na lista reservada. A revisão de domínio do primeiro promete o contrário | (a) versão nova dos modelos, com a verificação antes da análise documental; (b) a ocupação passa a ler a retirada posterior, em todo Edital; (c) deixar, com o aviso novo da Revisão | **Lançada a (a) em 26/12**: a versão 4 dos dois. A ordem ainda não foi confirmada com o Cefor, e tem um custo: a decisão 28 |
| 18 | **Ligar em produção o e-mail de que saiu o resultado da convocação** (`AVISOS_DE_DESFECHO`, pronto) | (a) ligar, com o aceite do risco por escrito; (b) esperar a validação institucional da `156` | **(a)**, como em 15/11 com os outros avisos. O texto diz que há resultado, e nunca qual. Desligado, a pessoa só descobre se entrar no portal |
| 19 | **Lugar do cartão "Precisa fazer outra coisa?"** no Centro do Edital | (a) na coluna da direita, abaixo da fase, como ficou; (b) acima da fase, à vista sem rolar; (c) como era | **(a)**. A `198` deixava a escolha para você, e o Centro encurtou 440 px com ela |
| 20 | **Avaliador avisado que ficou sem nenhuma entrevista** não recebe e-mail, pela `179`; a tela o nomeia e manda falar com ele | (a) manter; (b) enviar "você não tem mais entrevistas nesta Etapa" | **(b)**: evita que alguém compareça à toa |
| 21 | **Vaga de cota sem ninguém** (`155`, segunda entrega): a comissão leva a vaga à ampla por ato próprio | (a) terminar em PR separado, com nova revisão; (b) manter como hoje | **(a)**. Está quase pronta em `claude/225-destinacao-da-vaga`; saiu daqui porque a terceira revisão ainda achou um problema. Hoje, com a cota vazia, a vaga fica parada |
| 22 | **Gesto único para a lista vazia por pontuação** (parte da `155`) | (a) encerrar: a condução do marco inteiro já resolve; (b) construir, cerca de 900 linhas | **(a)** |
| 23 | **Requisito exigido de vários Perfis, com comprovante pedido só de um** | (a) deixar com quem elabora; (b) a Revisão avisar quando o texto do requisito se repete e o comprovante não; (c) ligar requisito e documento no Edital | **(a)** por ora: a (b) compara textos livres e erraria; a (c) é mudança grande |
| 24 | **Dois campos do Edital gravados e nunca mostrados** ("informações sobre a classificação" e "sobre a convocação") | (a) parar de gravar; (b) dar forma e exibir | **(a)**. Ninguém os lê, e o que dizem já tem campo próprio |
| 25 | **Marcar, em qualquer Etapa, se o resultado se publica** (planilha do TMD) | (a) só na verificação de cota, como hoje; (b) em toda Etapa decisória | **(b)**, se o Edital do TMD precisar. Vale confirmar com a equipe antes |
| 26 | **Papel Comunicação**: a `112` tirou o impedimento, e restam duas perguntas da `111` | (a) atribuir com o nome atual, só no Cefor; (b) esperar a segunda unidade | **(a)** |
| 27 | **Indeferido numa lista depois de aceito noutra**: você decidiu em 24/12 que quem registra o indeferimento diz até onde ele alcança | (a) construir agora; (b) esperar | **(b)**: hoje o GPS recusa a segunda chamada do mesmo curso, e o caso só existe em registro antigo |
| 28 | **Quem passa pela verificação de PPI e PcD.** Na versão 4 dos dois modelos ela alcança **todos** os inscritos da cota, e não só quem está nas vagas. A agenda das entrevistas não se publica com alguém sem horário, e sem ela o resultado da verificação também não | (a) entrevistar todos, como o texto do Edital diz ("os inscritos"); (b) o GPS limitar a verificação a quem o corte alcançou, com ajuste no texto; (c) o indeferido sair da reserva mesmo quando a verificação vem depois, em todo Edital | **Decidida em 26/12: (a).** É o que o texto diz, e a condução fica com uma chamada, uma agenda, um resultado e um recurso. A recomendação anterior era a (b), e a revisão mostrou o preço dela: quem é chamado depois podia perder a reserva sem aviso ou sem recurso |
| 29 | **Um terceiro modelo tem o mesmo defeito**: "cadastro de reserva por títulos com reserva de vagas" | (a) verificar todos antes da classificação, mudando o texto, que hoje convoca até três classificados por código; (b) deixar, com o aviso da Revisão | **(a)**, se o Cefor aceitar a mudança do texto: é o mesmo caminho dos outros dois |
| 30 | **Analisar documentos antes de verificar.** A espera pela verificação só começa com o primeiro resultado dela. Quem analisa antes pode convocar para a vaga reservada um cotista não verificado. Já era assim | (a) orientar a comissão; (b) o GPS esperar a verificação desde o começo, em todo Edital com verificação antes da análise | **Aprovada em 26/12: (b).** Junto entrou a trava da vaga: enquanto alguém do corte espera a verificação, a vaga reservada não vai à ampla |
| 31 | **No modelo por títulos, a vaga do cotista indeferido vai para a ampla, e não para o próximo cotista**, porque ele reverte pelo saldo | (a) deixar; (b) reverter só quando a lista da cota se esgota | **(b)**, com a confirmação do Cefor: é norma do Edital. Anda junto com a 11. Vale também para a vaga de quem foi verificado e ainda não teve os documentos analisados: por saldo, apurar pela tela nessa hora ainda a cede |

## Bloco 3 — Dependem de fora

| O quê | De quem | O que trava |
|---|---|---|
| Renúncia pelo portal (cinco perguntas da `208`) | Procuradoria e Cefor | Ligar em produção |
| Em qual lista fica quem foi chamado por duas do mesmo curso | Cefor, com a pós-graduação | A fila que espera essa pessoa |
| Base legal, retenção e descarte de dados; documento publicado com dado pessoal | Encarregado e Procuradoria | Receber dado real |
| PDF sem assinatura digital é aceito como ato? | Cefor | A validade do que o sistema publica |
| Formato da numeração do Edital; códigos de modalidade; colunas da planilha de matrícula | Cefor e Registro Acadêmico | A exportação para em código desconhecido |
| LDAP em produção, correio real, backup restaurado, ensaio numa VM limpa | Infraestrutura | Subir em produção |
| Vídeo da autodeclaração | Conselho Superior e CPVA | Toda a verificação por vídeo |
| Menção ao ifes-ads na política de privacidade | Ifes | Ligar a integração |
| Testes com pessoas e leitor de tela | Equipe | O aceite do primeiro Edital |
