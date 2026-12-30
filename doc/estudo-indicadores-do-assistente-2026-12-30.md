# Estudo: o que o assistente do Edital consegue demonstrar

*30/12/2026. Investigação enxuta, a pedido do usuário. Nada foi implementado, nenhum requisito foi criado e o produto não mudou. O protótipo
está em [`estudo-indicadores-do-assistente-2026-12-30/`](estudo-indicadores-do-assistente-2026-12-30/).*

> **Decidido pelo usuário em 30/12/2026.** A origem própria e a avaliação entram já (`257`). A retenção preferida é a **C**, e não a B que este estudo recomendava, e a página
> fica disponível desde o primeiro Edital, e não depois dele. A proposta que vale para as duas está em
> [proposta-duvidas-dos-visitantes-2026-12-30.md](proposta-duvidas-dos-visitantes-2026-12-30.md). O protótipo é o refinado.

## A pergunta

Ao fim de um Edital, o que o GPS consegue dizer, com evidência, sobre o assistente da página pública: quanto foi usado, o que as pessoas não
entenderam e quanto trabalho ele tirou da equipe?

## A resposta curta

| | O que | Por quê |
|---|---|---|
| **Dá para afirmar** | Quantas perguntas, de que tipo, sobre que partes do Edital, quantas o Edital não respondia e quantas falharam | Cada troca já grava estado, tipo, fontes citadas, versão e instante |
| **Dá para estimar** | Se a resposta esclareceu, entre quem quis dizer | Depende de uma pergunta nova no painel, e de mostrar sempre quantos responderam |
| **Não dá para demonstrar** | Atendimentos evitados, horas poupadas, pessoas atendidas e respostas corretas | Não há linha de base, o registro não tem identidade, e a conferência prova a citação, não o acerto |

A parte mais forte da ideia não é a desoneração: é saber **o que os candidatos perguntam e o Edital não responde**. Isso já sai do registro.

## O que o registro já tem

Uma tabela, `TrocaDoPiloto` (`duvidas/models.py`), sem coluna de identidade e com a pergunta mascarada (CPF, e-mail e telefone; um nome por
extenso passa). O que serve de indicador, sem coluna nova:

| Indicador | De onde sai | O que ele não é |
|---|---|---|
| Conversas iniciadas | `conversa` distinta | Não é pessoa: a conversa é do cookie, e "Nova conversa" abre outra |
| Perguntas, sugeridas e livres | linhas; a sugerida tem o estado `RESPOSTA_DA_SUGESTAO` e não chama o modelo | — |
| Respostas mostradas | estados `RESPONDIDA_E_CONFERIDA` e `RESPOSTA_DA_SUGESTAO` | Não é resposta certa: a conferência verifica que a citação é literal e a fonte existe |
| O Edital não informa, depende de leitura, fontes divergentes | `tipo` | — |
| Fora do escopo e de outra seleção | `tipo` | — |
| Sem resposta por falha | os outros estados (indisponível, tempo esgotado, excede o contexto, não passou na conferência) | — |
| Partes do Edital mais consultadas | `fontes_citadas[].lugar` | Faz as vezes de "assunto" sem classificar texto com IA |
| Antes e depois de uma Retificação | `versao` e `instante` | — |

Custo e latência **não** estão no banco para a página pública: tokens e segundos vão só para a linha de log `troca_do_piloto`
(`perguntar.py`, `_registrar`). O "Experimentar" (253) os grava, em `TrocaDoExperimento`.

## Os quatro pontos

### 1. A página pública não tem origem própria

`ORIGENS = (TELA, AVALIACAO, EXPERIMENTO)`. A página pública e o piloto da gestão gravam as duas como `TELA`
(`interface/painel_do_assistente.py`, nos dois envios, e `interface/assistente.py`). Sem separar, todo número da página pública conta junto as
sessões acompanhadas da equipe, e a exportação do piloto (`avaliar_assistente --exportar-conversas`, que lê `origem=TELA`) levaria texto de
candidato real.

**O que muda:** um valor novo em `ORIGENS`, a restrição `ck_troca_origem` numa migration, e o painel recebendo a origem de quem o chama. O
que já foi gravado fica como está: não há produção nem acervo.

### 2. A exclusão de hoje apaga os números junto com o texto

`excluir_registros_do_piloto` apaga a linha inteira de tudo que não é experimento, 90 dias depois do relatório final do piloto, à mão. Para a
página pública isso não serve por dois motivos: a âncora é um evento do piloto, e não sobra contagem nenhuma. O `RA-12` já pede uma retenção
própria; o que este estudo acrescenta é **o que ela deixa**.

| Opção | O que fica depois do prazo | Avaliação |
|---|---|---|
| A. Excluir a linha | Nada | É o que existe. Perde todo o histórico |
| **B. Esvaziar o texto e manter a linha** | Estado, tipo, origem, Edital, versão, instante, o lugar das fontes citadas e a resposta do polegar | **Recomendada.** Uma tabela só, e a página lê sempre do mesmo lugar |
| C. Somar numa tabela de contagens por dia e excluir a linha | Só totais por Edital e por dia | Mais fácil de defender, porque nada fica por conversa. Custa uma tabela e uma leitura que junta duas fontes |

Na B, saem `pergunta`, `trechos`, `conferencia` e o conteúdo das fontes. Fica, por linha, a chave aleatória da conversa e o instante. Se o
encarregado preferir que nada fique por conversa, a C entrega os mesmos números, menos "perguntas por conversa".

**O prazo corre por troca**, e não por um evento: N dias depois de gravada, a limpeza diária que já existe (`limpar_registros_expirados`, que
hoje apaga os experimentos vencidos) a esvazia. O N é do encarregado (`RA-3`).

**A consequência que precisa estar clara:** depois do prazo, da pergunta que o Edital não respondeu sobra a contagem, e não o que foi
perguntado. Quem quer aprender com elas lê enquanto o texto existe. É para isso a lista do protótipo.

### 3. "Isto esclareceu sua dúvida?"

Faz sentido, com três limites.

- **Uma pergunta só, com Sim e Não, em cada resposta mostrada.** Sem campo de comentário, que seria mais texto livre para reter. Sem a pergunta
  "você teria procurado a equipe?": é intenção hipotética de quem escolheu responder, e o percentual seria lido como atendimento evitado.
- **O "Não" mostra o caminho oficial**, com o e-mail do Edital. É coerente com a leitura proposta ao setor em
  [estudo-canal-oficial-e-assistente-2026-12-30.md](estudo-canal-oficial-e-assistente-2026-12-30.md): o assistente consulta, a comissão esclarece.
- **O número nunca aparece sem o tamanho da amostra.** "74% de 312 respostas avaliadas, em 2.431 mostradas", e não "74% esclareceram".

Custa uma coluna que aceita vazio na troca, uma rota no portal e um trecho em `_corpo_do_painel.html`, que é comum ao "Experimentar": lá e no
protótipo da gestão o trecho não aparece. Funciona sem script, como o resto do painel. **Precisa existir desde a primeira conversa**: é o único
dado que não se reconstrói depois.

O sinal é diferente conforme o tipo da resposta. "Não" numa resposta respondida pelas fontes diz que a resposta não serviu; "Não" em "o Edital
não informa" confirma uma lacuna do Edital. A página os separa.

### 4. A desoneração depende de uma conta que o GPS não tem

O único jeito crível de dizer "a equipe recebeu menos dúvidas" é comparar com o que ela recebia: e-mails de dúvida por Edital, divididos pelo
número de inscritos. O GPS não tem esse número, e nenhuma tela o produz. A trilha guarda as consultas do Apoio ao atendimento
(`APOIO_CONSULTAR`), mas elas são sobre a situação de uma pessoa, e não sobre o texto do Edital: não servem de linha de base.

São duas perguntas a mais para a conversa com o setor que o estudo do canal oficial já prevê:

5. Vocês contam, ou conseguem contar na caixa de entrada, os e-mails de dúvida de cada Edital de 2025 e 2026?
6. Daqui em diante, quem marca e conta esses e-mails, Edital a Edital?

Sem a resposta à 5, não há comparação com o passado, e o relatório do primeiro Edital com assistente só pode dizer o que foi usado. Com a 6,
passa a haver comparação entre Editais com e sem assistente. Mesmo assim será indício, e não prova: são poucos Editais por ano, e diferentes
entre si.

**O indicador a acompanhar, fora do GPS** (decisão do usuário, 30/12): **demandas de esclarecimento por 1.000 inscrições**, por edição. Exemplo com números fictícios:

| Edição | Inscrições | Demandas por e-mail | Por 1.000 inscrições |
|---|---:|---:|---:|
| 2025 | 2.000 | 320 | 160 |
| 2026 | 2.500 | 350 | 140 |
| 2027, com assistente | 3.000 | 210 | 70 |

- Conta-se a **conversa** de atendimento, e não cada resposta da mesma sequência.
- Só a dúvida sobre o Edital. Pedido sobre a situação de uma pessoa fica fora, ou se conta à parte.
- O levantamento das edições anteriores e a contagem futura são do setor. O GPS não lê caixa de e-mail.
- No exemplo, dá para afirmar que a taxa caiu 50% em relação à edição anterior. **Não** dá para afirmar que foi o assistente: o texto do Edital, o público, o prazo e o próprio
  GPS também mudam de um ano para o outro.

**Cuidado com a frase.** A linha proposta ao setor é que o assistente não substitui a comissão. Um relatório que diga "atendimentos
substituídos" a contradiz. O que o registro sustenta é "perguntas respondidas com o que já estava publicado".

## O que fazer, em três listas

**Essencial, junto com a abertura da página pública** (cabe na entrega do `RA-12`, que já é devida):

- a origem própria da página pública;
- a retenção que esvazia o texto e mantém a linha, na limpeza diária;
- a pergunta do polegar, se o usuário a quiser.

**Procedimento, sem código:**

- as perguntas 5 e 6 ao setor;
- ao encarregado, junto do `RA-3`: o prazo do texto, a opção B ou C, e quem na gestão pode ler o texto livre enquanto ele existe;
- a frase do painel que diz ao visitante que a pergunta fica registrada, sem identificação, por N dias (texto do `RA-9`).

**Pode esperar o primeiro Edital aberto:**

- a página "Dúvidas dos visitantes" do protótipo. Até lá, os mesmos números saem de uma consulta ao banco;
- a visão de vários Editais, a exportação, a classificação de assunto por IA, a contagem de cliques em "Atendimento oficial" e o custo por
  Edital.

## O que este estudo não fez

Não pesquisou referências externas sobre avaliação de assistentes no setor público, não mediu nada contra o serviço de IA do Ifes e não leu o
que o LiteLLM guarda das perguntas — a `252` já registra que o GPS não consegue verificar isso (FR-15628), e a confirmação é de quem administra
o serviço.
