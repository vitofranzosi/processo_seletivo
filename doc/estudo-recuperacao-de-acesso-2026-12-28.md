# Recuperação de acesso do candidato que perdeu o e-mail — 28/12/2026

Estudo e proposta, sobre a `main` em `c159426f8`. Responde à decisão D-4 da auditoria de suporte do mesmo dia. **Nada foi implementado, e não há
spec.** O [protótipo](estudo-recuperacao-de-acesso-2026-12-28/prototipo.html) mostra as telas que mudam.

> **Virou a [spec 237](../specs/237-recuperacao-de-acesso/spec.md) no mesmo dia, com as decisões do usuário e o escopo reduzido por ele. Onde os dois divergem, vale a spec.** O protótipo desta pasta é o da spec.

## 1. A recomendação

**Três coisas antes da produção, nesta ordem:**

1. **Prevenir e orientar** (pequeno). Convidar quem enviou inscrição a cadastrar um segundo e-mail, com a tela que já existe. E dizer, nas duas telas em que a
   pessoa trava, com quem falar: hoje nenhuma das duas diz.
2. **Um procedimento escrito** de uma página: que prova se aceita, quem confere, em quanto tempo. O texto está na §7, pronto para ajustar.
3. **Um ato na gestão** (uma spec pequena): duas pessoas autorizam um e-mail novo para a conta. A candidata entra por ele, com o código de sempre, e confirma o
   CPF. As telas dela já existem; o que falta é a autorização.

**O procedimento sozinho não basta.** Nenhuma tela do GPS põe um e-mail numa conta a que a pessoa não chega. Sem o ato, o procedimento terminaria em alguém no terminal
do servidor, gravando na trilha que a própria candidata se associou ao endereço.

**O prazo da convocação não pede nada novo.** A comissão já pode corrigir a convocação de uma pessoa, com motivo. Falta decidir quando usar isso.

**Se o ato atrasar**, o limite real é o primeiro prazo que corre pelo portal, recurso ou convocação, e não a abertura das inscrições. Até lá, quem perdeu o e-mail ainda
pode se inscrever de novo com outro.

**Você decide quatro pontos** (§8): as provas aceitas, quem autoriza, a regra do prazo e a emenda da FR-090.

## 2. O que existe hoje

| O que | Onde |
|---|---|
| Só entra quem prova um e-mail por código. A conta aceita vários, e qualquer um deles abre a mesma conta | [`models.py:63`](../backend/processo_seletivo/identidade/models.py), FR-010 da `010` |
| A pessoa acrescenta, troca o principal e remove em "Acesso à conta", **só de dentro** | [`portal/urls.py:32-43`](../backend/processo_seletivo/portal/urls.py), [`views.py:2008-2144`](../backend/processo_seletivo/portal/views.py), FR-016 a FR-018 |
| Os avisos e a convocação vão **só ao principal** | [`endereco.py:16-25`](../backend/processo_seletivo/identidade/application/endereco.py) |
| Um e-mail novo que consta de inscrição antiga abre o convite "Encontramos participação anterior", confirmado por CPF | [`associacao.py:42-56`](../backend/processo_seletivo/identidade/application/associacao.py) e `:132-170`, FR-050 a FR-052 |
| Quem já entrou com o e-mail novo e ficou com uma conta vazia pode juntá-la à antiga, pelo mesmo convite | [`associacao.py:213-239`](../backend/processo_seletivo/identidade/application/associacao.py), FR-053 a FR-055 |
| Contas com inscrição nunca se fundem | FR-056 |
| CPF e nascimento congelam no primeiro envio, e continuam congelados se a inscrição for cancelada | [`credenciais.py:49-71`](../backend/processo_seletivo/identidade/application/credenciais.py), FR-9210 da `190` |
| O Gestor vê CPF completo e nascimento da inscrição, com motivo e trilha | [`consulta.py:547`](../backend/processo_seletivo/inscricoes/application/consulta.py), FR-8312 da `180` |

**A FR-090 supõe um procedimento que não existe.** Ela manda a mensagem de recusa apontar "o procedimento institucional existente", e nenhum foi escrito: é a pendência
CA-17, de outubro. E a indicação só aparece na tela do convite e na do limite de pedidos. Testei o caminho de quem perdeu a caixa:

- pede o código ao endereço antigo: a tela manda olhar o spam, e não cita contato;
- entra com outro e-mail: ganha uma segunda conta e lê "Você ainda não possui inscrições", sem explicação e sem contato.

## 3. Os casos

| Caso | Hoje | O que fazer |
|---|---|---|
| **A caixa existe, mas está cheia ou bloqueada** | O código não chega | Recuperar a caixa com o provedor. É a primeira pergunta do procedimento |
| **Há um segundo e-mail na conta** | Entra por ele, mas os avisos vão ao antigo | A pessoa resolve sozinha: entra e troca o principal |
| **Sem inscrição enviada** | Entra com outro e-mail e começa de novo; perde o rascunho | Nada a recuperar |
| **Inscrição enviada, período aberto** | Pode se inscrever de novo com outro e-mail. Abre um caso de CPF coincidente, e, confirmada a mesma pessoa, vale a mais recente no Perfil (FR-8440 da `182`) | Recuperar é melhor: evita o caso e o reenvio dos documentos. Inscrever-se de novo é a saída se o período estiver acabando |
| **Inscrição enviada, período encerrado** | Não entra. Perde avisos, pendências e o comprovante | Recuperar, sem urgência |
| **Convocada, prazo correndo** | Ver abaixo | Recuperar no mesmo dia e, se couber, corrigir o prazo |
| **Recurso em prazo** | Só a titular interpõe ([`interpor.py:62`](../backend/processo_seletivo/recursos/application/interpor.py)), e o prazo não se estende para uma pessoa | Recuperar no mesmo dia. Se o prazo passar, o GPS não registra o recurso: a comissão decide fora dele |
| **CPF errado depois do envio** | Entra normalmente; o CPF é que não se corrige. O errado vai para a planilha de matrícula ([`exportar.py:239`](../backend/processo_seletivo/matriculas/application/exportar.py)) | **Não é perda de acesso**, e fica fora desta proposta (§9) |
| **Duas contas: a nova está vazia** | A nova não leva à antiga | A recuperação junta as duas (testado) |
| **Duas contas: a nova já tem rascunho ou inscrição** | Não se fundem | Recuperar a antiga com um terceiro endereço |

### A convocada, em detalhe

- **Convocação por mensagem que o servidor recusou na hora**: o envio conta como falha, e o prazo nem começa
  ([`comunicar.py:277-284`](../backend/processo_seletivo/convocacao/application/comunicar.py), [`prazo.py:38`](../backend/processo_seletivo/convocacao/domain/prazo.py)). Se o servidor aceitou e a
  mensagem voltou depois, o GPS não sabe, e o prazo corre.
- **Convocação por publicação**: o prazo corre, e ela pode saber pela página do Edital sem conseguir entrar.
- **Num Edital que atende pelo portal, a comissão não a socorre por outro caminho.** O recebimento presencial é recusado com 409
  ([`recebimento.py:89-95`](../backend/processo_seletivo/convocacao/application/recebimento.py)); o aceite exige os documentos conferidos e o Requerimento enviado, sem exceção
  ([`desfechos_cabiveis.py:134`](../backend/processo_seletivo/convocacao/domain/desfechos_cabiveis.py) e `:197`, FR-11533 da `211`).
- **Vencido o prazo, ela entra no lote do não atendimento**: devia algo e nada enviou. O lote não deixa tirar uma pessoa
  ([`alcance.py:91`](../backend/processo_seletivo/convocacao/domain/alcance.py)). Para poupá-la, a comissão corrige o prazo **antes** do lote; depois, só tornando o registro sem efeito (`212`).

## 4. As saídas, comparadas

| | **A. Só o procedimento** | **B. Ato na gestão** (recomendado) |
|---|---|---|
| **O que é** | Texto que diz com quem falar e o que provar | Além do texto, autorizar um e-mail novo na ficha da inscrição |
| **Resolve** | A caixa que ainda se recupera, o segundo e-mail esquecido, a nova inscrição no período aberto | Também quem perdeu a caixa de vez |
| **Quem autoriza** | Ninguém tem como, dentro do GPS | Uma pessoa confere e pede; outra confirma |
| **Prova** | A mesma do B | Presença com documento, ou pedido assinado no gov.br (§5) |
| **Risco de tomada de conta** | Alto se virar comando no servidor: a função associa sem pedir código, e a trilha registra a candidata como autora, sem motivo (testado) | Baixo: prova forte, duas pessoas, código na caixa nova, CPF, e aviso aos e-mails antigos |
| **Efeito no certame** | Nenhum | Nenhum: inscrição, documentos, ordem e prazo não mudam |
| **LGPD** | A prova chega por e-mail, sem regra de guarda | O GPS guarda o endereço, o tipo de prova, o motivo e quem autorizou; nunca o documento |
| **Tamanho** | Texto | Uma spec pequena: uma tabela, um bloco na ficha, uma confirmação |

**Um comando em vez da tela** economizaria pouco e poria a infraestrutura no meio de um prazo de dias. A Constituição também não aceita: a jornada tem de ser feita pelo canal de quem a
pratica, sem shell (princípio VI).

### O que descartei

| Ideia | Por quê |
|---|---|
| Perguntas pessoais, CPF com data de nascimento | A FR-090 da `010` e a FR-8310 da `180` proíbem, com razão: são dados que outros conhecem |
| Código por SMS ou WhatsApp ao telefone da inscrição | O telefone nunca foi provado, e números trocam de dono. Serve para avisar, não para provar |
| Foto ou cópia do documento por e-mail | Quem tem a cópia do RG de alguém passaria por essa pessoa |
| Chamada de vídeo | Prova mais fraca, e não deixa registro. As outras duas cobrem perto e longe |
| A comissão registrar documentos por ela | Contraria a forma de atender que o Edital publicou, e o Requerimento continuaria faltando. Com o acesso de volta, ela mesma faz tudo |
| Entrar com a conta gov.br | Resolveria pela raiz, mas é uma integração inteira, e nem todo candidato tem a conta. Fica para depois |

## 5. O ato, em detalhe

**As provas.** Uma das duas:

- **Presencial**: documento original com foto, mostrado a uma pessoa do Cefor, de um campus ou de um polo. Compara-se com o nome e o CPF da inscrição e com o
  documento que ela já enviou, quando houver. O documento é mostrado, e não copiado.
- **À distância**: pedido em PDF **assinado no gov.br**, conferido no [VALIDAR](https://validar.iti.gov.br), do ITI. Assinar exige
  [conta prata ou ouro](https://www.gov.br/pt-br/servicos/assinatura-eletronica). O texto assinado tem de trazer **o e-mail novo, o protocolo e a data**: sem isso, um PDF antigo serviria para qualquer endereço.

**Os passos:**

1. O Gestor abre a ficha da inscrição, informa o e-mail novo, o tipo de prova e o motivo.
2. Outra pessoa, com a mesma permissão, vê o pedido e confirma. Quem pediu não confirma.
3. O GPS avisa todos os e-mails que a conta já tem. Se a caixa se perdeu, ninguém lê; se é golpe, a titular lê. O Gestor também liga para o telefone da inscrição, se houver.
4. A candidata entra pela tela de sempre com o e-mail novo, recebe o código e confirma o CPF. O endereço vira o principal.
5. Sem uso em cinco dias, a autorização vence. Antes do uso, pode ser cancelada.

**Por que ainda pedir o CPF.** Se o Gestor errar uma letra do endereço, o código vai para um estranho. O CPF impede que ele entre. Ele não vira prova: só confirma o que duas pessoas
já autorizaram.

**Por que cabe numa spec pequena.** Simulei a autorização fazendo o endereço autorizado contar como participação anterior. As telas atuais levaram a pessoa à conta antiga nos dois casos:
primeira entrada, e conta vazia já criada. O CPF errado foi recusado. Faltaram três coisas, que o ato acrescenta:

- **o e-mail novo não virou o principal**: os avisos continuariam indo para a caixa perdida;
- **nada foi para a trilha**: a `235` já prevê o evento da reconciliação (FR-13750);
- **nenhum e-mail antigo foi avisado**.

**O que não muda.** O e-mail antigo continua na conta, e ela o remove se quiser. O endereço gravado na inscrição e no comprovante fica como está.

**O que resta de risco.** Documento falso apresentado pessoalmente, e conta gov.br invadida. O aviso e a trilha permitem descobrir. Quem entra vê os dados da conta e pode praticar atos sem volta;
por isso a segunda pessoa vale o custo, mesmo numa equipe pequena.

**Uma conta pode ter inscrições em mais de uma unidade**, e a autorização dá acesso a todas. Com o Cefor sozinho, não importa; com a segunda unidade, a spec precisa voltar a isto.

### A emenda da FR-090

A prova presencial já cabe nela: é a "conferência documental que o balcão já pratica". O pedido assinado, não: pela letra, é "envio de documento para suporte". **Proponho emendá-la**, porque a
proibição mira a cópia de documento, que qualquer um pode ter, e a assinatura só sai de dentro da conta gov.br do titular. Sem ela, quem mora longe de um polo ficaria sem saída. Texto sugerido:

> A recuperação de acesso de quem perdeu todas as credenciais é ato institucional, praticado por duas pessoas, com motivo e trilha. A prova é a conferência presencial de documento original ou
> pedido assinado eletronicamente pelo titular no gov.br, com o endereço novo no texto assinado. Continuam proibidas as perguntas pessoais, as combinações de dados cadastrais e o envio de cópia
> de documento. A tela em que a pessoa não consegue entrar DEVE dizer com quem falar.

## 6. O prazo e a prevenção

### O prazo da convocação

A correção já existe (`120`): vale para uma pessoa, mesmo com o prazo vencido e sem desfecho, exige motivo e fica no histórico. Só não cabe enquanto a
apuração das vagas estiver desatualizada, e a tela diz isso (FR-3839). Regra que proponho:

- **Pediu antes do vencimento**: a comissão devolve os dias entre o pedido e a liberação do acesso. Só esses; não é prazo novo.
- **Pediu depois**: o prazo não reabre, salvo falha da instituição ou do GPS.
- **Nunca automático**: corrigir é decisão da comissão, igual para todos.

Assim o risco de perder a caixa fica com a pessoa, e o da demora em atender, com a instituição. O encadeamento importa: **primeiro o acesso, depois a correção**, para que a mensagem nova saia para o
endereço novo.

### O segundo e-mail

Já existe inteiro; ninguém é convidado a usá-lo. O link "Acesso à conta" fica no alto de "Minhas inscrições", e nada diz para que serve.

- **Onde**: em "Minhas inscrições" e na página da inscrição enviada, a quem tem inscrição enviada e um e-mail só. É uma frase com link para `conta/emails`; some quando houver dois.
- **Quando**: depois do envio. Antes, atrapalharia quem está no prazo; depois, a pessoa tem o que perder e a caixa ainda funciona.
- **Sem obrigar, e sem janela que interrompa.**
- **O texto não promete demais**: o segundo e-mail serve para **entrar**. Os avisos continuam indo só ao principal. Mandá-los a todos os endereços mudaria a fila de avisos, e não recomendo agora.

### As duas telas que não orientam

- **Na tela do código**: "Não tem mais acesso a este e-mail? Entre com outro e-mail da sua conta. Se não tiver outro e já se inscreveu, fale com…". A frase é igual para todo endereço, e não revela quem tem conta.
- **Na lista vazia**: "Já se inscreveu com outro e-mail? Entre com ele. Se o perdeu, fale com…".

O contato é o do atendimento geral (`PORTAL_ATENDIMENTO`), até o contato por Edital ficar pronto. Essas telas nem sempre sabem de qual Edital a pessoa veio.

## 7. O procedimento, pronto para ajustar

> **Candidato que perdeu o e-mail**
>
> 1. **Responda sem confirmar nada.** Quem escreve pode não ser a pessoa. Não diga se há inscrição, nem repita dados.
> 2. **Pergunte se a caixa se recupera** (cheia, senha esquecida) e se há outro e-mail na conta. Muitos casos terminam aqui.
> 3. **Veja se há prazo correndo.** Convocação ou recurso: atenda no mesmo dia. Sem prazo: até três dias úteis.
> 4. **Peça a prova**: presença com documento original com foto, no Cefor, num campus ou num polo; ou o pedido abaixo, assinado no gov.br. Não aceite foto nem cópia de documento; se chegar, apague.
> 5. **Confira** o nome e o CPF com a inscrição. Se o CPF não bater, pare e leve à presidência.
> 6. **Ligue para o telefone da inscrição**, se houver, e avise que o pedido foi feito.
> 7. **Registre no GPS**, e peça à segunda pessoa que confirme.
> 8. **Escreva ao endereço novo**: "Entre com este e-mail e confirme o CPF que você informou na inscrição".
> 9. **Se há convocação com prazo**, avise a comissão da data do pedido e da data da liberação.
>
> *Pedido para assinar:* "Eu, [nome completo], CPF [número], peço que o acesso à minha conta de candidato, da inscrição [protocolo], passe a ser feito também pelo e-mail [endereço novo], porque perdi o acesso
> ao anterior. [Data]"

Quem não souber o protocolo informa o Edital e o curso ou a vaga. O pedido assinado fica na caixa que o recebeu, pelo prazo de guarda que a instituição definir, e não entra no GPS.

## 8. O que fica pronto, e o que você decide

| Quando | O que | Tamanho |
|---|---|---|
| **Já, sem esperar a `235`** | As duas orientações e o convite do segundo e-mail | Pequeno |
| **Antes da produção** | O procedimento, com as decisões abaixo | Texto |
| **Antes da produção, depois da `235`** | O ato na gestão. Mexe em `associacao.py` e nas telas de acesso, e usa os eventos que a `235` cria | Uma spec pequena |
| **Pode esperar** | Entrada pelo gov.br; avisos a mais de um endereço; correção do CPF; a regra para mais de uma unidade | — |

| # | Decisão | O que eu faria |
|---|---|---|
| **R-1** | Que provas valem | As duas da §5. Se o gov.br não for aceito, quem mora longe depende de um campus ou polo que confira por vocês |
| **R-2** | Quem autoriza | Dois Gestores, com permissão própria. Exige que haja sempre dois; se um faltar, o Administrador institucional concede o papel a outra pessoa. Dispensar a segunda pessoa é mais rápido e deixa a conta de alguém nas mãos de um só |
| **R-3** | A regra do prazo | Devolver só os dias gastos entre o pedido e a liberação, para quem pediu antes do vencimento |
| **R-4** | Emendar a FR-090 | Sim, com o texto da §5 |

O encarregado de dados deve conhecer o fluxo antes da produção, em especial a guarda do pedido assinado. R-1 e R-3 merecem uma leitura jurídica: afetam direito de candidato.

## 9. Limites, e o que fica fora

- **CPF errado depois do envio.** A tela manda falar com o atendimento, e o atendimento não tem o que fazer. A `182` só registra incompatibilidade de CPF quando há duas inscrições com o mesmo número. Com o período aberto, a
  saída é cancelar e se inscrever por outra conta, com outro e-mail, porque o CPF congela na conta antiga. Fechado, resta anotar e corrigir na matrícula, à mão. É outra decisão.
- **Achado de passagem.** A reconciliação por CPF, que já existe, acrescenta um e-mail à conta sem avisar o principal ([`views.py:1598-1615`](../backend/processo_seletivo/portal/views.py)), e a FR-018b manda avisar. O ato
  proposto passa pelo mesmo ponto e corrigiria os dois.
- **O que executei.** Quatro casos num banco de teste próprio, com o endereço autorizado simulado: o caminho de hoje, a primeira entrada, a conta vazia e a associação pelo terminal. O caso da convocação foi reproduzido pela
  auditoria; aqui, li o código.
- **O que não verifiquei.** O comportamento do correio do Ifes com caixa encerrada. E o que o VALIDAR mostra de quem assinou: guias não oficiais dizem nome e parte do CPF. Teste com um PDF antes de fechar a R-1.
- **O protótipo é desenho**: não usa as folhas de estilo do GPS nem foi validado com a equipe.
