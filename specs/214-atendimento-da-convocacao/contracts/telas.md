# Contrato das telas

`‹…›` é valor. O que não está aqui continua como hoje. Protótipos:
[comparação](../../../doc/auditoria-atendimento-da-convocacao-2026-12-23/prototipos/index.html).

## 1. A página da convocação

### Título

| Situação | Título |
|---|---|
| `TAREFA_NO_GPS`, `ORIENTADA`, `SO_NO_EDITAL` | *Você tem uma convocação!* |
| `PARTE_FEITA` | *Acompanhe sua convocação* |
| `VENCIDA` | *O prazo desta convocação terminou* |
| `FECHADA` | *O envio pelo portal está encerrado* |
| `RESULTADO` | *Resultado da sua convocação* |

São os da `121` e da `154`. Nenhum muda de texto.

### Por que a pessoa foi chamada

| Espécie | Frase |
|---|---|
| vaga inicial | *A comissão chamou você para uma das vagas da lista ‹lista›, pela sua posição na classificação.* |
| vaga que vagou | *A comissão chamou você porque uma vaga da lista ‹lista› ficou livre, e você é a próxima pessoa na classificação.* |
| para regularizar | *A comissão chamou você para regularizar a sua situação na lista ‹lista›, porque há vaga.* |

### O que fazer

| Situação | Título do bloco | Texto |
|---|---|---|
| `TAREFA_NO_GPS`, documentos | *O que você precisa fazer* | a frase da `121`: *Você ainda precisa corrigir 1 documento, enviar 2 documentos e preencher o Requerimento de Matrícula.* |
| `TAREFA_NO_GPS`, só Requerimento | o mesmo | *Preencher e enviar o Requerimento de Matrícula. É a única coisa que esta convocação pede pelo GPS.* |
| com orientação além da tarefa | acrescenta *Fora do GPS* | a orientação |
| `ORIENTADA` | *O que você precisa fazer* | a orientação: *‹o que fazer›*; *Quando*; *Onde*; *O que levar*; *Outras instruções* |
| `SO_NO_EDITAL` | *O que você precisa fazer* | *Esta convocação não pede documento nem formulário pelo GPS. Veja no Edital se há algo a fazer fora dele, dentro do prazo.* E o trecho, aberto |
| `PARTE_FEITA`, só Requerimento | *Nada a fazer agora* | *Recebemos o seu Requerimento de Matrícula em ‹data e hora›. A comissão ainda vai concluir a análise.* |
| `PARTE_FEITA`, com documento | *Nada a fazer agora* | as frases da `154`, sem mudança: a de conclusão, a da conferência terminada e a do opcional |
| `VENCIDA`, com pedido pelo GPS | *E agora?* | o núcleo do prazo decorrido da `118` e o que ficou sem envio. Com orientação, mais: *Se você atendeu fora do GPS, guarde o comprovante. O GPS não recebe essa informação.* |
| `VENCIDA`, sem pedido | *E agora?* | *O prazo terminou em ‹data›, às ‹hora›. O fim do prazo não decide nada sozinho: quem registra o resultado é a comissão, e ele aparece nesta página. Se você atendeu fora do GPS, guarde o comprovante. Se não conseguiu atender, fale com ‹contato›.* |
| `FECHADA` | *E agora?* | *Este Processo Seletivo foi encerrado, e o portal não recebe mais envios.* E o contato. *Cancelado*, quando for o caso |
| `RESULTADO` | *O que vem depois* | a frase simples do desfecho e o próximo passo, da `156` |

*Quando* é *"De ‹início› a ‹vencimento›, ‹horário›"*; sem início, *"Até ‹vencimento›, ‹horário›"*; sem vencimento, só o que
houver. Sem prazo correndo, a frase de `SO_NO_EDITAL` termina em *"fora dele."*. Com o prazo não iniciado, *Quando* diz só o horário, e o opcional não diz até quando.

**O trecho:** *"O que o Edital diz em «‹título›»"*, um por seção, com *"Trecho do Edital publicado. O que vale é o Edital
inteiro."*

**Link secundário**, onde não há ação principal: *Conferir o que você enviou*, quando algo chegou; senão, *Ver o Edital
publicado*. O do Requerimento enviado continua *Conferir o Requerimento de Matrícula enviado*.

**Consequência** (`TAREFA_NO_GPS`, `ORIENTADA`, `SO_NO_EDITAL`, com prazo correndo): a frase de não atendimento da `063`.
**Ressalva:** a da `121`; sem pedido pelo GPS, *"Esta convocação ainda não é o resultado: a comissão o registra depois."*

### Onde você está

Lista ordenada, com os estados *Feito*, *Agora*, *Em paralelo*, *Depois*, *Prazo encerrado*,
*Envio encerrado*, *Nada obrigatório* e *Sem registro no GPS*. As contagens da `118` vêm em *Sua parte* (a corrigir, a
enviar) e em *Com a comissão* (aguardando conferência, conferidos). O item
atual leva `aria-current="step"`. No caso externo, *Com a comissão* diz: *"o GPS não recebe confirmação do que é feito fora
dele; a comissão registra o resultado"*.

### Desistência

`details` no fim, com o resumo *"Não vou ocupar esta vaga"*. Dentro: a frase de hoje da `208`, a oferta de ajuda (fora do
resultado) e a ação *"Desistir desta vaga"*, com contorno vermelho. Quem não pode desistir pelo portal vê ali com quem falar.

## 2. Acompanhamento e "Minhas inscrições"

*O que fazer* lê a mesma frase da página, sem o trecho nem a orientação inteira. Só com o Requerimento a preencher, diz a ação, e não
a frase inteira. O link principal leva à convocação:

| Situação | Rótulo |
|---|---|
| `TAREFA_NO_GPS`, documentos | os da `118` |
| `TAREFA_NO_GPS`, só Requerimento | *Preencher o Requerimento de Matrícula*, direto ao formulário, com o rótulo da página |
| `ORIENTADA`, `SO_NO_EDITAL` | *Ver como atender* |
| demais | os da `118` |

A palavra do selo da lista depois do vencimento é da Frente 2 do roadmap documental, e não muda aqui.

## 3. A relação publicada (página e PDF)

No grupo com orientação, depois do prazo: *"Como atender"*, com os campos preenchidos, na mesma ordem e com os mesmos rótulos
da página do candidato. Sem orientação, nada muda.

## 4. A gestão

### A orientação, nos quatro formulários que convocam

Os titulares, a chamada da fila, a regularização e a correção. Um parcial, `_orientacao_do_atendimento.html`:

1. *"O candidato lerá: ‹o que o GPS já diz›."*
2. *"Há algo a fazer fora do GPS?"* — recolhido; aberto quando algo vem preenchido.
3. Os campos: *O que a pessoa precisa fazer*; *Onde*; *A partir de*; *Horário de atendimento*; *O que levar*; *Outras
   instruções*. Sob *Onde* e *A partir de*: *"Do Evento «‹evento›» do Cronograma"*, quando for o caso.
4. Junto do rótulo de cada campo, e ligada a ele: *"Este texto será mostrado ao candidato."* E, uma vez, acima dos
   campos: *"Ele também fica público, na relação de convocados, e vai no e-mail. Não ponha dado de nenhuma pessoa."*
5. Havendo anterior: *"Partir da orientação de ‹data›"*, que preenche tudo, menos as datas.

Escolher o Evento preenche sem script, ao conferir: a conferência mostra o resultado e permite mudar. Local ou início
diferentes dos do Evento: *"O Cronograma publicado diz ‹valor›."* É aviso, e não impede.

Na correção, a orientação vigente vem preenchida. Mudou: passa pela conferência, como a correção com complemento. Convocação
sem vencimento aceita a correção só da orientação.

### A conferência

- *O que cada pessoa lerá*: o texto da página, com e sem orientação.
- Junto da confirmação, na publicação no GPS:

  | Caso | Frase |
  |---|---|
  | todas com endereço | *6 pessoas serão avisadas por e-mail.* |
  | alguma sem | *5 pessoas serão avisadas por e-mail. 1 não tem endereço: ‹nome›.* |
  | avisos desligados | *Nenhum e-mail sairá: o envio de avisos está desligado nesta instalação.* |
  | convocar sem publicar | *Ninguém será avisado agora. O e-mail sai quando a publicação for registrada.* |

- Sem pedido e sem orientação: *"O candidato não terá local nem horário nesta página: ele lerá o trecho do Edital. Se há
  algo a fazer fora do GPS, diga acima."* É aviso, e não impede.
- Para regularizar, por publicação: *"O prazo corre da publicação. Se o Edital o conta de outro fato, informe uma data que o
  respeite."*

As mesmas frases de contagem valem na página de publicação da `149` e no registro da publicação externa.

### Depois de confirmar

*"6 avisos na fila de envio."*, com o link para a situação deles.

### O cartão do convocado e a tela

- Cartão: *"Aviso por e-mail: ‹situação›"* e, na falha, *"Reenviar o aviso"*. Indeterminado: *"não se sabe se saiu"*, e o
  reenvio pede justificativa. Na fila além do limite: *"parado na fila desde ‹hora›"*. Sem endereço: *"procure a pessoa por outro
  meio"*.
- Tela: *"Avisos desta convocação: 5 aceitos pelo servidor de correio, 1 não saiu."*, com a relação dos que não saíram.
- *Avisar os convocados desta publicação* continua, com *"já avisada"*.

### Minhas atividades

*"Ver 2 avisos de convocação que não saíram"*, com o Edital, o prazo mais próximo e o link para a relação dos que não saíram.
