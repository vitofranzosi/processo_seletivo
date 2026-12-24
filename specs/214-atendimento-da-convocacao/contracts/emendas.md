# Emendas às specs de origem

O texto entra em cada spec na primeira tarefa da implementação, com a marca *"revista pela `214`, que vigora com a
implementação dela"* e a redação anterior preservada ao fim da alínea. Antes de aplicar, reler a redação vigente: a `211` e a
`213` podem tê-la mudado.

### Entrega A

| Spec | Requisito | Redação nova |
|---|---|---|
| `118` | FR-3735 | A ordem da página é a da FR-11800. O *Andamento* deixa de ser bloco: as contagens da FR-3727 vão aos passos. |
| `118` | FR-3743 | Sem documento pedido na chamada, a tela MUST seguir a estrutura da FR-11800 e a tabela da FR-11801. |
| `121` | FR-3859 | A chamada MUST dizer: contexto, título, motivo, prazo, o que fazer com a ação, consequência e ressalva. |
| `121` | FR-3860 | A frase da etapa sai: o que se pede é dito em *o que fazer*. |
| `121` | FR-3865 | As contagens MUST aparecer em *Onde você está*, nos passos *Sua parte* e *Com a comissão*, só as que contam algo, sem barra, percentual nem frase de conclusão. |
| `121` | FR-3867 | Encerrada ou com desfecho, a chamada não tem ação principal, consequência nem ressalva. MUST ter os passos e o link secundário da FR-11801. |
| `121` | FR-3868 | Sem documento pedido, valem o título da FR-3858, o cartão do prazo da FR-3861, a correção da FR-3869 e a estrutura da FR-11800. |
| `154` | FR-6201 | Sem nada pedido pelo portal, a pessoa MUST ser tratada como com algo a fazer até o vencimento ou o desfecho, com o que fazer da FR-11801. O sistema continua sem verificar o cumprimento externo, e a página MUST dizê-lo (FR-11804). A consequência aparece na página e no acompanhamento. Só com o Requerimento já enviado, o link para conferi-lo é secundário. |
| `063` | FR-1175 | Sem documento, a ação MUST ser a da FR-11812. A frase *"siga as instruções do Edital para esta convocação"* deixa de existir. |
| `156` | FR-6442 | As três frases da FR-11813, no [contrato das telas](telas.md). |
| `208` | UX-2900 | Escrita na própria `208`, pelo refinamento da renúncia de 23/12/2026: fim da página, dentro de um bloco recolhido. Aqui não se repete. |

### Entrega B

| Spec | Requisito | Redação nova |
|---|---|---|
| `010` | FR-084 | Acrescenta uma situação: o **aviso da convocação publicada** (`214`), a cada pessoa convocada por publicação, criado pela confirmação da publicação ou do registro dela, que disse antes quantas pessoas seriam avisadas e quem não tem endereço. Não é a convocação, não inicia nem altera prazo, e não sai se a convocação deixou de estar em curso. O texto do sistema não leva modalidade, lista, posição, nome, CPF nem protocolo. *"Aviso disparado pela publicação sem decisão humana"* continua fora: a decisão é a confirmação que declarou o alcance, como na sétima. O total de situações é o vigente mais uma. |
| `066` | FR-1241 | Acrescenta a origem: convocação comunicada por publicação, ligada à convocação de cada pessoa. |
| `066` | FR-1243 | Publicar ou retificar resultado NÃO DEVE disparar aviso. Comunicar convocação **por publicação** cria o aviso da `214`; a confirmação que declarou o alcance é o gesto. |
| `066` | FR-1254 | Acrescenta: no aviso da `214`, o texto é do sistema, com a orientação do ato quando houver. |
| `066` | FR-1257 | Acrescenta: no aviso da `214`, o rodapé cita a publicação ou a referência, diz que o aviso não a substitui e que o prazo é o da convocação, conforme o Edital, e não muda com o recebimento do e-mail. |
| `066` | FR-1274 | Acrescenta: aviso da `214`, base de gestão da comissão do Processo. |
| `121` | FR-3883, FR-3884 | As frases das obrigações são as do [contrato das mensagens](mensagens.md), com as linhas de orientação, só opcional, já enviado e nada pedido; e a ressalva dele. |
| `121` | FR-3886 | A lista do que a mensagem não contém vale para o texto do sistema. A orientação do ato entra como foi escrita. |
| `121` | FR-3888 | A convocação por publicação continua sem **mensagem de convocação**. Ela tem o aviso complementar da `214`. |
| `159` | FR-6802 | Acrescenta: quantas pessoas serão avisadas por e-mail, e quais não têm endereço. |

### Entrega C

| Spec | Requisito | Redação nova |
|---|---|---|
| `149` | FR-5712, FR-5714 | Acrescenta, por grupo, a orientação de atendimento do ato. No mesmo recorte, orientações diferentes formam grupos diferentes, na ordem dos atos. |
| `149` | FR-5716 | As orientações gerais continuam texto do sistema. A orientação de atendimento, texto da comissão, MUST ser dita à parte, uma vez por grupo, depois de conferida como sairá. |
| `154` | FR-6200, FR-6202, FR-6203, FR-6209 | A orientação de atendimento do ato conta como algo a fazer, até o vencimento ou o desfecho, mesmo com tudo enviado pelo GPS: o título é *"Você tem uma convocação!"* e a consequência aparece. |
| `120` | FR-3838, FR-3841 | A ação MUST aparecer também em chamada sem vencimento. Nela, o vencimento novo é dispensado **só** quando a orientação muda. |
| `125` | FR-3991, FR-3992 | Os campos da orientação entram na lista. A frase fica junto do rótulo de cada um; o bloco que os recolhe esconde o campo e a frase juntos, nunca só a frase. |
| `125` | FR-3997 | A correção que muda a orientação passa pela mesma conferência que a que tem complemento digitado. |

### Entrega A2 *(23/12/2026)*

| Spec | Requisito | Redação nova |
|---|---|---|
| `121` | FR-3862 | O que falta é o título do bloco, e não uma frase abaixo dele. |
| `118` | FR-3730 | No acompanhamento, a ação é o título da página; as frases vêm abaixo. |
| `063` | FR-1178 | Na convocação em aberto, o título no lugar de *"Nada por enquanto"*. |
| `154` | FR-6209 | Sem consequência quando tudo o que falta é condicional. |

As quatro já estão nas specs de origem. Fica para a Entrega C a FR-3864 da `121`: a consequência não aparece em *Nada a fazer*.

**Ponto compartilhado com a `211`.** A regra da FR-11879 acrescenta uma condição à situação da resposta dela. A emenda se
escreve na spec da `211`, já mergeada, na mesma tarefa.

**O cartão da pessoa virou a página da pessoa** (`216`, FR-12130), que entrou na `main` antes desta entrega. Onde esta spec diz
"cartão" na tela da convocação, leia essa página: a situação do aviso e o reenvio (FR-11842, FR-11843) moram nela, e o quadro tem a relação de quem
não foi avisado (FR-11844).
