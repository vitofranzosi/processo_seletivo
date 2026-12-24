# Contrato das telas

Protótipos: [comparação](../../../doc/estudo-proximo-passo-do-convocado-2026-12-23/prototipos/index.html). `‹…›` é valor. O
bloco, os passos e *O que vem depois* são os da Entrega A2 da `214`.

## 1. Elaboração, etapa Perfis

No bloco *Declarado uma vez para todos os Perfis* e no cartão de cada Perfil, nesta ordem: *Como a convocação é comunicada*;
**Onde a convocação é publicada** (só no bloco do Edital, e só com publicação); **Como a pessoa convocada atende**; **Evento do
Cronograma em que se atende** (só em *Pessoalmente* e *Por outro canal*).

| Opção | Consequência dita junto dela |
|---|---|
| *Não declarado* | *A publicação do Edital pede esta resposta.* |
| *Pelo GPS* | *Envia no portal os documentos e o Requerimento pedidos na convocação.* |
| *Pessoalmente* | *Leva os documentos. O portal mostra a lista e não recebe arquivo.* |
| *Por outro canal* | *Faz em outro sistema ou por e-mail. O portal não recebe arquivo.* |
| *Nada a fazer* | *Valem os documentos da inscrição. Nada pode ser pedido na convocação.* |
| *A comissão diz em cada convocação* | *Quem convoca é obrigado a dizer o que fazer.* |

Embaixo: *"A pessoa convocada lerá: ‹título›. ‹onde›. ‹quando›. ‹o que levar›."* Na Revisão, a mesma frase, seguida do texto das
seções de convocação e de matrícula.

Sem script, os campos dependentes ficam à vista, com a condição escrita no rótulo.

## 2. A página da pessoa convocada

| Forma | Título do próximo passo | Campos | Ação principal | O que vem depois |
|---|---|---|---|---|
| `VIA_GPS` | o da `214` | — | a da `214` | o da `214` |
| `IN_PERSON`, com documentos | *Entregar os documentos pessoalmente* | Onde · Quando · O que levar | *Ver o que levar* | *A comissão confere os documentos e registra o resultado, que aparece nesta página. O GPS não registra a sua entrega, e a confirmação não aparece aqui. Se receber um comprovante, guarde.* |
| `IN_PERSON`, só condicionais | *Entregar documentos pessoalmente, se for o seu caso* | os mesmos | a mesma | o mesmo, antes: *Se nenhum for o seu caso, você não precisa fazer nada.* |
| `IN_PERSON`, sem documentos | *Comparecer pessoalmente* | Onde · Quando | — | o mesmo |
| `OTHER_CHANNEL` | o que a comissão escreveu; sem isso, *Atender por outro canal* | Onde · O que ter em mãos · Ao terminar | *Abrir ‹endereço›*, se for `http(s)` | *A comissão registra o resultado, que aparece nesta página.* |
| `NOTHING` | *Você não precisa fazer nada* | — | — | *A comissão registra o resultado, que aparece nesta página. Se tiver dúvida, fale com ‹contato›.* |
| `STATED_IN_CALL` | o que a comissão escreveu | os da orientação | a do GPS, se houver | o da `214` |

- **Quando**: com o prazo do Evento, *A partir de ‹início›, até o fim do prazo*; com outro prazo, o início da comissão ou nada.
  Com horário da comissão, ele vem junto. **Sem horário**, acrescenta *Confira o horário de atendimento antes de ir* (FR-12075).
- **Antes do início**, o passo diz *A partir de ‹início› · com você*, e não *Agora*.
- **Fora do GPS**, a página diz *não aparece nesta página*, e nunca que o GPS *não recebe* o que a pessoa mandou: lido por quem não
  conhece o portal, parece que o e-mail não chegou.
- **`NOTHING`** explica: *Sua matrícula usa os documentos que você enviou na inscrição. Não é preciso comparecer nem enviar de
  novo.* Em Perfil sem matrícula, *Valem os documentos que você enviou na inscrição.* Não há cartão de prazo; o vencimento fica
  em *Sobre esta convocação*.
- **A lista** é a do Edital, com a instrução publicada. Instrução longa fica recolhida em *Como deve ser o documento*.
- **O trecho do Edital** continua, recolhido.

### Com recebimento registrado (Entrega 2)

| Registro | Título | Texto |
|---|---|---|
| sem pendência | *Aguardar a análise da comissão* | *Recebemos os seus documentos. Registrado em ‹data›. Não falta nada seu.* |
| com pendência | *Levar o que falta* | cada item, com o motivo; o local e o prazo de novo |

Depois do prazo, a pendência aparece sem mandar levar: *Faltou: ‹itens›*, e o contato.

### Os passos

O segundo passo tem o nome da ação. Em `NOTHING`, *Documentos da inscrição · Já enviados*, e a análise é o passo atual.
Em entrega pessoal sem registro e com o prazo vencido, *Prazo encerrado*, com *A entrega não aparece aqui*.

## 3. A gestão

### Conferência da convocação (`215`)

- **Onde será publicada**: *Na página desta seleção, no GPS. Definido no Edital, em «‹seção›».* Sem campo e sem *Alterar*.
- **O que a pessoa recebe**: *Atendimento: pessoalmente. Definido no Edital.* *Para mudar, retifique o Edital.* Depois, os campos
  que cabem à comissão, e o texto como a pessoa o lerá, com *do Edital* ou *da comissão* junto de cada parte.
- **Regularização**: *O Edital não diz o que se faz neste caso. Diga o que a pessoa precisa fazer.*
- **Edital sem declaração, com documentos**: *Este Edital manda apresentar os documentos na área do candidato. Para receber
  pessoalmente, retifique o Edital.*

### Cartão da pessoa convocada

| Forma | No lugar da situação dos documentos |
|---|---|
| `IN_PERSON`, sem registro | *Entrega pessoal: nenhum recebimento registrado. O registro é opcional.* e *Registrar recebimento* |
| `IN_PERSON`, com registro | *Recebido em ‹data›, por ‹quem›*, e o que faltou |
| `OTHER_CHANNEL` | *Atende por outro canal. O GPS não acompanha.* |
| `NOTHING` | *Nada é pedido a esta pessoa.* |

**Registrar recebimento** abre a lista com tudo marcado, os condicionais em grupo próprio e desmarcados. Desmarcar um
incondicional pede o motivo, *que a pessoa lerá*. Botão: *Registrar recebimento de ‹n› documentos*.

### Aviso depois de Retificação

*O Edital mudou o local de atendimento depois destas ‹n› convocações. Elas continuam mostrando o anterior.* Com o link para
corrigir cada uma. Mudou a forma: *O Edital mudou como se atende. Estas ‹n› convocações seguem a forma anterior até o resultado.*

## 4. O e-mail e a relação

O e-mail da `214` diz *Seu próximo passo: ‹título›*, com *Quando* e *Onde*, sem nome de documento. Em `NOTHING`, o assunto não traz
prazo, e o corpo diz *Você não precisa fazer nada*; o prazo da convocação fica no fim, com os dados do ato. A relação e o PDF trazem *Como atender* com o mesmo texto.
