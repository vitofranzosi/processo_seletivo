# Research: A conferência da convocação com uma decisão (215)

As decisões de produto, D-001 a D-005, estão na [spec](spec.md). Aqui, as técnicas. Lido na branch com o PR 712 e
a `211` integrados, em 23/12/2026.

## R-001 — A resposta vigente em duas consultas

**Decisão.** Um módulo novo, `convocacao/application/lugar.py`, lê a convocação mais recente do Edital entre os Perfis
que a versão vigente declara por publicação, com `versao` igual à vigente e sem `registro_externo`. Se uma
`ConvocacaoPublicada` de efeito *convoca* a cita, o lugar é o GPS, e o item é o da publicação. Senão, é outro lugar.
**Quem informou** é a primeira publicação do Edital com aquele item sob aquela versão: reaproveitar não troca o nome.

**Por quê.** A forma de comunicar não é coluna da convocação: sai do conteúdo da versão. Filtrar pela versão vigente
resolve as duas perguntas, a da forma e a da Retificação, sem ler versão por linha. **Descartado**: uma tabela de
resposta por Edital (D-001).

**O nome.** A `211` já tem `convocacao/application/resposta.py`, a situação da resposta da pessoa. Este é `lugar`.

## R-002 — A escolha em blocos recolhidos, sem script e sem ida ao servidor

**Decisão.** As opções são sempre um grupo de rádios no formulário. Com resposta vigente, elas ficam num `details`
fechado, *Alterar*, já marcadas; acima dele, a linha que diz o lugar. Aberto o bloco, a linha some. Os campos de cada
opção, as frases e o rótulo do botão dependem do rádio marcado, por CSS (`:has`). O mesmo desenho serve ao prazo.

**Por quê.** Os valores viajam no próprio formulário, fechado ou aberto, e nada se perde (FR-11913). `display:none`
tira a opção não escolhida também do leitor de tela. **Descartados**: uma etapa *alterar* no servidor, com mais um
estado da página; e script, que a CSP admite em arquivo, mas que a tela não precisa.

**Sem `:has`** (navegadores anteriores a 2023), as duas opções aparecem com os campos, e o servidor continua decidindo.

## R-003 — O campo vazio é recusado pelo servidor, e não pelo navegador

**Decisão.** O item e a autoridade não levam `required` na forma por publicação. A recusa volta no campo, pelo caminho
do PR 712.

**Por quê.** Há um botão só. Um campo `required` da opção não escolhida, oculto, impediria o envio sem que o navegador
conseguisse mostrar o motivo. Na forma por mensagem, a autoridade está sempre à vista e continua `required`.

## R-004 — O lugar vem do rádio, e a falta dele é recusada na tela

**Decisão.** `etapa=confirmar` nas três formas, e `veiculo` com o lugar. Saem `confirmar-gps` e `confirmar-externo`.
Sem lugar, a view recusa com `lugar_nao_informado`, na conferência e na correção. O comando não muda: sem veículo, ele
convoca e não publica, como a `159` definiu.

**Por quê.** A regra da tela é não deixar ambíguo; a do comando protege outros chamadores. Com o lugar *em outro lugar*,
a autoridade não é enviada: ela não assina nada, e uma vencida recusaria um ato que não a usa.

## R-005 — A versão do Edital entra no que se confere

**Decisão.** O resumo assinado passa a levar a identidade da versão vigente, e o formulário a leva num campo. Versão
diferente: a conferência volta, e as marcas enviadas são ignoradas.

**Por quê.** É a FR-11916. Nos titulares, o alcance já a assinava; na chamada de uma pessoa, não.

## R-006 — O prazo muda na própria conferência

**Decisão.** O vencimento e o Evento deixam de ser campos ocultos e moram no bloco *Alterar* do prazo. O último prazo
conferido viaja à parte. Prazo inválido: a página é recomposta com o último conferido, e o digitado volta no campo, com a
recusa.

**Por quê.** Voltar ao formulário exigiria guardar o digitado na sessão, o que a FR-4807 da `140` proíbe, ou no
endereço, e a frase pode ter dado pessoal. **Consequência**: revê a FR-4814 e a FR-5820.

## R-007 — O tempo que falta é outro texto

**Decisão.** `tempo_ate(instante, agora)` em `prazo_apresentado.py`: *"40 minutos"*, *"5 horas"*, *"1 dia e 3 horas"*,
*"7 dias"*. Menos de 48 horas é curto. A frase do prazo, que o resumo assina, fica só com data e hora.

**Por quê.** Se o tempo entrasse no resumo, a conferência voltaria a cada minuto (FR-11926). A contagem de dias da
mensagem individual continua assinada: ali o texto que sai muda de fato (`140`).

## R-008 — Uma autoridade, um texto; várias, uma lista

**Decisão.** Um parcial, `_quem_assina.html`, nos quatro lugares da FR-11918: conferência, correção, pendentes e página da
`149`. Com uma, texto e campo oculto. Os outros atos do GPS seguem com `_escolha_da_autoridade.html`.

**Por quê.** A decisão do usuário foi sobre a convocação. Mudar o parcial comum alcançaria a Retificação e o comunicado.

## R-009 — O fundamento com os nomes públicos

**Decisão.** `fundamento.da_convocacao` recebe `vaga` e `lista`, de `publicar.nomes_publicos`, no lugar de `recorte`. O texto
do não atendimento continua com os rótulos de hoje, e `rotulos` fica para ele.

**Por quê.** É a mesma função que a relação pública usa, e assim o candidato lê o mesmo nome nos dois. O texto é gravado
no ato, e nada relê o antigo: a FR-11951 sai de graça, e o teste a prende.

## R-010 — A resposta depois do ato lê as convocações

**Decisão.** A sessão continua levando o declarado. A tela da convocação lê, das convocações dele, nomes, vencimento e a
comunicação, e compõe a resposta. O aviso manual abre com a comunicação da publicação.

**Por quê.** O declarado guarda identificadores. Levar nomes na sessão duplicaria dado pessoal.

## R-011 — A linha do e-mail diz o que existe hoje

**Decisão.** Por publicação: *"Nenhum e-mail sai sozinho. Depois de publicar, você pode enviar um aviso."* Com os avisos
desligados na instalação, diz isso. A `214` troca a linha pela contagem.

## R-012 — A trilha cita a primeira publicação com o mesmo item

**Decisão.** Ao publicar, se já houve publicação do Edital com o mesmo item sob a mesma versão, a razão da trilha acrescenta
*"como na ‹N›ª publicação"*.

**Por quê.** É verdade quer o item tenha sido reaproveitado, quer digitado igual, e dispensa um sinal enviado pela tela, que
um formulário forjado poderia mentir.
