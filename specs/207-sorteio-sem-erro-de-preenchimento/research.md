# Research: Configurar o sorteio sem erro de preenchimento

## R-001 — De onde saem os nomes

**Decisão**: `editais/domain/nomes_do_sorteio.py`, com o nome de cada dado pelo caminho dele (`occurrenceAt`,
`normalization/text`) e o rótulo de cada opção fechada.

**Por quê**: hoje há quatro tabelas — os templates, `retificacao.py`, `alteracoes.py` e a terceira posição de
`CAMPOS_DO_METODO` — e é por isso que divergiram. O domínio é o único lugar que todas podem importar: a condução do
sorteio não pode depender da interface (FR-521 da `035`).

**Alternativa recusada**: usar `CAMPOS_DO_METODO`. Ela também rotula a redação 1 do documento (R-002).

## R-002 — O documento não pode mudar com os nomes

A terceira posição de `CAMPOS_DO_METODO` encabeça os pares do método na redação 1 do PDF, a que prova documentos
antigos. A Revisão, a mensagem de caractere sem grafia e a tela do sorteio liam a mesma posição.

**Decisão**: a tabela fica como está e passa a ser só do documento; as telas leem a de R-001. A segunda posição, a
frase que completava as recusas, sai de uso nas mensagens. Um teste congela os rótulos do documento.

## R-003 — Uma regra só para "cedo demais"

`_extracao_inviavel` sabe a resposta, mas a embrulha num achado sobre o snapshot inteiro.

**Decisão**: extrair dela duas funções públicas, sem mudar comportamento: o fim das inscrições (com os recuos de
hoje: nenhum ou mais de um período, cancelado, sem término) e o limite inviável de um método. O achado e a tela
chamam as duas.

**Alternativa recusada**: rodar a validação inteira a cada tecla e procurar o código do achado. Custa o snapshot
completo e só responde quando algum marco já grava a forma "por sorteio".

## R-004 — Como a tela acompanha o que se digita

**Decisão**: um fragmento (`GET`, como todos os da composição) recebe os campos do bloco e responde só com trechos
que o htmx troca pelo `id`. A troca é do **conteúdo** de cada lugar, e não do elemento: região viva substituída não é
anunciada (UX-2801). Pedido novo cancela o anterior.

**Por quê**: a data com fuso, o texto do documento e a viabilidade já existem no servidor. Uma segunda conta em
JavaScript seria a segunda redação que a FR-11126 proíbe.

**A tabela dos Perfis** lê o resumo do bloco e não calcula (FR-963); depois da troca, relê.

**O cartão que usa o do Edital** repete a extração dele. O script copia o texto pronto do bloco para os cartões;
sem script, vale o gravado.

## R-005 — O texto do documento para um sorteio ainda não gravado

`pdf.dados_do_sorteio` recebe snapshot, Perfil e marco. **Decisão**: montar um snapshot mínimo, com o método da tela e
um marco por sorteio que o usa, e chamar a mesma função. O texto é o do documento por construção. O corte usa
`frases_do_corte` com o snapshot do rascunho, como a Revisão.

O concurso passa antes pela mesma limpeza de zeros à esquerda da gravação.

## R-006 — Nenhum Evento é "o do sorteio"

O tipo do Evento é texto livre e não há vínculo com o marco. O caminho não aponta data para o sorteio pela comissão
(FR-11124). Vincular Evento e sorteio é mudança de modelo, fora daqui.

## R-007 — A janela

Começo: o fim das inscrições. Fim: o limite da `102` — 00h00 do dia da extração, para fonte que publica só a data;
o próprio instante, para a que publica hora. Mostra-se o último dia inteiro disponível ("até o fim de 29/01/2027").
Quando começo e fim caem no mesmo dia, mostram-se as horas e a duração em minutos: é o caso do minuto único.

## R-009 — A sugestão das regras usuais

**Decisão**: constante em `editais/domain/regras_usuais_do_sorteio.py`, mostrada pela leitura e levada aos
campos por script; o servidor só a oferece quando nenhuma das sete regras existe.

**Por quê**: os três modelos por sorteio da `201` trazem as mesmas cinco regras, já revistas. Ler do catálogo
em execução faria a sugestão mudar com uma versão nova de um só modelo; a constante, com um teste que a
compara à versão atual de todos, obriga a decidir.

**Alternativas**: preencher ao escolher "por sorteio" (recusada: é o valor por padrão que a `021` e o
comentário do cartão proíbem); levar a pessoa a partir de um modelo (não serve a quem já começou); um passo a
passo (mais telas para dois dados).

## R-010 — Uma frase à vista

**Decisão**: `AJUDAS` guarda `(frase, resto)`. A frase fica abaixo do campo; o resto, no "Como preencher" e,
para o concurso, num detalhe ao lado. O cartão do marco continua com a ajuda inteira, só para leitor de tela.

**Por quê**: com tudo à vista, o aviso que evita o engano se perdia entre cem palavras.

## R-008 — As regras como frase, e quando não

Com as três redações e os quatro valores fechados presentes e conhecidos, a frase aparece e os campos ficam num bloco
fechado. Faltando algum, ou vindo de origem um valor que este sistema não executa, o bloco vem aberto. Nenhum campo
sai do formulário, nenhum nome de campo muda e nenhum é `required` em bloco fechado.
