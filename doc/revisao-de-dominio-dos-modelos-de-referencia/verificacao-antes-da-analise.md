# Revisão de domínio — a verificação da autodeclaração antes da análise documental

> **Status: versão 4 dos dois modelos, lançada por ordem do usuário em 26/12/2026** (decisão 17 da
> [spec 225](../../specs/225-forca-tarefa-de-pendencias/decisoes-para-o-usuario.md)). **O Cefor ainda não confirmou a ordem.** As demais
> respostas de cada modelo são as dos registros anteriores, e não foram reabertas.

**O que estava errado.** O texto dos dois modelos diz que o indeferido na verificação sai da lista reservada e fica só na ampla. O GPS só
aplica essa saída quando a verificação vem **antes** da Etapa que o corte alimenta, que é a análise documental. Na versão 3 ela vinha depois:
o indeferido, e quem faltava, continuavam ocupando a vaga reservada.

| | Modelo | Ordem das Etapas na versão 4 | Prévia |
|---|---|---|---|
| **VA-1** | Ingresso por sorteio, com reserva | Verificação PPI, verificação PcD, análise documental | [PDF](previas/previa-ingresso-por-sorteio-com-reserva-v4.pdf) |
| **VA-2** | Ingresso por títulos, com reserva | Prova de Títulos, verificação PPI, verificação PcD, análise documental | [PDF](previas/previa-ingresso-por-titulos-com-reserva-v4.pdf) |

## O que mudou em cada um

### VA-1 — Ingresso por sorteio, com reserva

- **Cronograma.** Os dois blocos trocam de lugar. O da verificação vai 28 dias para trás, e a convocação sai três dias depois da
  classificação preliminar. O da análise documental vai 28 dias para a frente. O dia da semana de cada data, os prazos de recurso, o resultado
  final e a aula inaugural não mudam.

### VA-2 — Ingresso por títulos, com reserva

- **Cronograma.** O resultado, o recurso e o resultado dos recursos eram um Evento só para os títulos e para os documentos. Agora os títulos
  têm os deles, nas mesmas datas, e a análise documental tem três Eventos novos, depois da verificação: o resultado sai cinco dias depois
  do definitivo da verificação, com dois dias de recurso, como hoje.
- **O resultado final e o início do curso vão nove dias para a frente**, com a mesma distância entre os dois.
- **A Prova de Títulos passa a ter Evento.** O que ela dividia com a análise documental ficou só dela.

### Nos dois

- **Uma frase do texto.** O indeferido *"será mantido como deferido na lista de Ampla Concorrência"* vira *"será mantido na lista"*: os
  documentos ainda não foram analisados, e ninguém está deferido.
- As outras frases servem à ordem nova. O texto já diz que os **inscritos** nas vagas reservadas são convocados para a verificação.

## VA-3 — O que a ordem nova custa

Conferido no GPS, no modelo por sorteio, com 30 inscritos PPI para 2 vagas e 15 suplentes.

- **Todos os inscritos PPI e PcD entram na verificação**, e não só os que estão no número de vagas. O corte só limita a análise documental.
  Na versão 3, a verificação recebia só quem tinha passado pela análise documental.
- **A comissão pode verificar só parte.** Quem não foi verificado espera, e não ocupa vaga; os outros seguem para a análise, a ocupação e a
  convocação. Espera também quem está no corte da **ampla** e se inscreveu como PPI ou PcD: ele precisa ser verificado para ter o documento
  analisado.
- **A espera vale desde o começo** (decisão 30 da `225`, 26/12). A análise documental só recebe o cotista depois do resultado dele na
  verificação, haja ou não o primeiro; quem não é cotista segue sem esperar.
- **A vaga reservada não vai à ampla enquanto alguém do corte espera a verificação.** No modelo por títulos, o Centro só oferece a apuração
  daquela lista depois, e o comando recusa a que cederia vaga; a ampla segue. No modelo por títulos, que reverte pelo saldo, apurar cedo passava as vagas da cota para a ampla.
- **Verificando só parte, três coisas ficam para trás:**
  - o Centro do Edital continua pedindo para distribuir e avisar os que faltam, até o fim, e, passado o período, para registrar a ausência
    deles. **Não registre**: a ausência os tira da lista reservada;
  - a agenda das entrevistas não se publica enquanto houver inscrito PPI sem horário;
  - sem a agenda publicada, o GPS não publica o resultado preliminar nem o definitivo da verificação, que o Cronograma promete.
- **Na prática, quem usa o modelo entrevista todos os inscritos PPI**, em todos os polos. Com muitos inscritos, isso pode ser inviável, e é a
  primeira pergunta ao Cefor.
- **Nos títulos, o corte não traz suplentes.** Cada indeferido abre uma vaga que só se preenche com a faixa seguinte, e quem entra por ela
  precisa ter sido verificado.

**Decidido pelo usuário em 26/12/2026: ficam todos os inscritos.** Limitar a verificação a quem o corte alcança chegou a ser construído e
saiu da entrega ([`226`](../../specs/226-verificacao-de-quem-o-corte-alcancou/spec.md)): criaria chamadas em etapas, cada uma com aviso,
agenda e recurso próprios.

## O que confirmar com o Cefor

1. A verificação antes da análise documental, e o Cronograma dos dois.
2. Se todos os inscritos PPI e PcD são mesmo verificados, ou só os que estão nas vagas e na suplência. No segundo caso, o texto muda, e o GPS
   precisa passar a limitar a verificação a quem o corte alcançou.
3. A verificação PcD continua sem data no Cronograma, como na versão 3.

## O que se viu e não se mudou

- **O cadastro de reserva por títulos tem o mesmo aviso.** A entrevista de verificação vem depois da Prova de Títulos, a última Etapa que a
  classificação lê, e o indeferido continua na lista PPIQ. Lá não basta trocar a ordem: o texto só convoca para a entrevista até três
  candidatos por código, já classificados.
- **A alínea *d* da matrícula** cancela a matrícula de quem não participa da verificação, e a seção da classificação diz que ele fica na
  ampla. As duas frases já estavam nas versões anteriores.

## Evidência

- As mudanças de cada arquivo, com o motivo, estão em [`reescritas/`](reescritas/).
- `tests/integration/editais/test_verificacao_antes_da_analise_nos_modelos.py` percorre o certame nos dois modelos: a pessoa indeferida e a
  ausente saem da reserva, continuam na ampla, e a vaga PPI vai à próxima da lista. O mesmo roteiro, na versão 3, mostra as duas na vaga.
- [ ] **A confirmação da ordem pelo Cefor.**
