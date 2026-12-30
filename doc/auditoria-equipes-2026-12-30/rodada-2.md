# Segunda rodada: a página "Equipe do Processo"

30/12/2026. **Só protótipo, à espera da sua validação.** Abra [prototipo-rodada-2.html](prototipo-rodada-2.html): um arquivo, dados fictícios, com dois Processos no alto da página.

## O que mudou em relação à primeira rodada

1. **Uma tabela só.** A lista de pessoas é também onde se distribuem as Etapas: um clique na célula põe ou tira. Some a troca entre "ver a pessoa" e "alterar a Etapa".
2. **Tudo na mesma página.** Adicionar, reaproveitar e substituir abrem ali mesmo.
3. **Várias pessoas de uma vez.** Procura-se por nome ou e-mail, escolhem-se quantas quiser, e a função e as Etapas valem para todas. Uma lista de e-mails colada também serve.
4. **Prontidão no alto.** Só o que falta ocupa linha, com o botão que resolve. O que está certo cabe numa linha só.
5. **Saíram** os três cartões de resumo, os grupos em caixas e a maior parte dos textos de apoio.

## Cliques

"Hoje" é a tela real; as rodadas, os protótipos. Contados por roteiro, a partir da página da equipe aberta.

| Tarefa | Hoje | 1ª rodada | 2ª rodada | Páginas, hoje → agora |
|---|---|---|---|---|
| Montar 3 pessoas em 3 Etapas | 13 | 11 | **5** | 6 → 1 |
| Montar 20 pessoas em 5 Etapas | 26 | não medido | **21** | 6 → 1 |
| Reaproveitar parte de uma equipe | não existe | 3, a equipe inteira | **5**, com dois ajustes | 1 |
| Substituir quem preside | 6 | não medido | **3** | 2 → 1 |
| Substituir avaliador no meio do trabalho | 14, ou 15 com a conferência da `248` | 4 | **3** | 8 → 1 |
| Escolher quem falta numa Etapa | 2 | 3 | **3** | 1 → 1 |

Os 21 cliques da equipe de 20 são 19 marcações, uma por avaliador, mais adicionar e salvar.

## Simulações repetidas na tela real

Com a `248` aplicada e login institucional, num banco descartável.

| Pedido | Resultado |
|---|---|
| Comissão com 20 servidores, cinco Etapas | 26 cliques, em duas telas. No protótipo, 21, numa página |
| Substituição de presidente | 6 cliques: promover um, rebaixar o outro. O GPS recusa a ordem inversa, e diz por quê |
| Avaliador com 4 pendentes e 2 concluídas | [A saída avisa](capturas/correcoes/81-conferir-saida.png); o [Centro](capturas/correcoes/82-centro-redistribuir.png) e [Minhas atividades](capturas/correcoes/83-marta-atividades.png) pedem a redistribuição; as 4 chegaram a Lia e as 2 ficaram |
| A mesma pessoa em dois Processos | Rui em PS-2026-011 e PS-2026-020: sair de um não mexeu no outro |
| Dois Editais e quatro cursos | Montado na tela. **A [Distribuição](capturas/correcoes/71-distribuicao-quatro-cursos.png) não mostra o curso de cada inscrição, nem filtra por ele.** Só a conferência dos documentos pode ser por curso |
| Quem recebe a atribuição | Lia abriu Minhas atividades e viu "Avaliar 4 inscrições" |
| Reaproveitar parte de uma equipe | Só no protótipo: o GPS não tem isso hoje |

A distribuição sem o curso é o achado novo desta rodada. Com bancas por curso, hoje se distribui conferindo o protocolo à parte. Fica registrado, e não está em nenhuma das três frentes.

## O que cada pedido virou

| Pedido | No protótipo |
|---|---|
| Pesquisa por nome ou e-mail | A partir de 3 letras. Depende da decisão abaixo |
| Homônimos | O e-mail aparece junto do nome só quando há dois iguais ([captura](capturas/rodada-2/13-homonimos.png)) |
| Situação de acesso | Na linha de cada pessoa, e na prontidão com quem concede |
| Alteração e substituição no contexto | Um painel abre sob a linha da pessoa, com o que vai acontecer |
| Trabalho em andamento | Ao desmarcar alguém com avaliação pendente, a barra de salvar diz quantas ficam sem quem conclua |
| Passar avaliações paradas | A divisão é mostrada antes de confirmar. Nada muda sozinho |
| Reaproveitar com revisão | Pessoa por pessoa e função por função. O que não existe neste Edital é dito, e não vem |
| Vários Editais | Um seletor de Edital. A linha diz quando a pessoa atua também no outro |
| Vários cursos | O avaliador atende todos os cursos do Edital, e a página diz isso. É a regra de hoje |
| Pessoa em outro Processo | Dito na linha, só para quem pode ver o outro Processo |

**O que já existe em "Quem faz o quê"** continua sendo a leitura de base. Com esta página, o bloco do Centro pode virar uma linha com o link, em vez de uma segunda lista de nomes.

## Limites

- A equipe grande no celular fica longa: 26 pessoas somam 7.300 px. A busca atende, mas distribuir Etapas é tarefa de tela grande.
- O protótipo não simula impedimento nem conflito de agenda, só os menciona.
- **Ninguém da equipe experimentou ainda.** Antes de especificar, vale ver duas ou três pessoas fazendo as tarefas da tabela.

## O que preciso de você

1. **Aprovar este desenho para virar spec**, ou dizer o que muda.
2. **A busca por nome para quem monta a comissão.** O texto que você enviou a aprova; confirmo aqui porque ela emenda a FR-018 da `011` e a FR-3112 da `107`. Proponho as travas que a tela de Acessos já tem: 3 letras, 10 resultados, só nome e e-mail.
