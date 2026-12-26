# Contrato: as telas

> **Emenda de 23/12/2026.** As seções 1 a 4 trazem o refinamento de UI/UX aprovado pelo usuário (UX-2900, UX-2906 a UX-2910).
> A redação anterior está no fim deste arquivo. As seções 5 e 6, da gestão, **não mudaram**: a parte delas entra depois da spec
> 211.

Rotas e textos. Os [wireframes](../wireframes/) mostram a ordem e a hierarquia; o texto que vale é o daqui. "‹curso›" é o nome do
Perfil. "‹contato›" é o canal da unidade; sem canal, a frase que o cita sai inteira.

## Rotas do portal

| Rota | Método | O que faz |
|---|---|---|
| `inscricoes/‹id›/convocacao/renunciar` | GET, POST | consequências; o POST pede o código |
| `inscricoes/‹id›/convocacao/renunciar/confirmar` | GET, POST | código, declaração e botão; o POST confirma |
| `inscricoes/‹id›/convocacao/renuncia` | GET | a renúncia e a situação dela |
| `inscricoes/‹id›/convocacao/renuncia/‹id›/comprovante` | GET | o PDF |

Sem sessão, o acesso, como na página da convocação. Para outra pessoa, 404. Os envios do POST voltam ao foco no erro.

## 1. Página da convocação

**Na frase da consequência** (UX-2906), logo depois da ação principal, no mesmo peso do texto:

> Se você não atender no prazo, a comissão poderá registrar o não atendimento desta convocação. **Se não quiser a vaga, você pode
> [desistir dela].**

Sem documento pedido, a página não diz a consequência, e a segunda frase fecha o parágrafo de "O que fazer". Ela só aparece a quem
pode renunciar pelo portal e **não** aceitou vaga em outra lista do mesmo Perfil: a renúncia alcançaria também a vaga aceita. O caminho
leva às consequências.

**No fim, depois de tudo**, um bloco recolhido (UX-2900):

> ▸ Não vou ocupar esta vaga
>
> Você pode desistir dela. É uma decisão definitiva: antes de confirmar, você verá o que muda.
> [Desistir desta vaga] *(contorno vermelho)*
> Precisa de ajuda com os documentos ou com o prazo? Fale antes com o atendimento: ‹contato›.

Com aceite registrado: "Você já aceitou esta vaga e ainda pode desistir dela. É uma decisão definitiva: antes de confirmar, você
verá o que muda.", sem a linha da ajuda.

Sem oferta por idade ou por passagem, o mesmo bloco, só com: "Neste caso, a desistência é tratada diretamente com o atendimento:
‹contato›."

## 2. Consequências

Título: **Renunciar à vaga**. Abertura:

> Renunciar é desistir da vaga de forma definitiva. Nada foi registrado ainda.

*(aceite numa lista e convocação em outra)* Aviso próprio, antes do quadro: "**Quer continuar com a vaga já aceita em ‹lista›? Então
não renuncie.** A renúncia encerra as duas: a vaga aceita e a convocação em ‹lista›."

Quadro com o protocolo da inscrição, as listas em que ela concorre e, com mais de uma convocação alcançada, cada uma delas numa
linha: ‹lista›, ‹n›ª chamada. Quando as convocações já nomeiam todas as listas, a linha das listas sai.

**O que acontece se você renunciar**

- Você deixa de concorrer em **‹curso›**, em todas as listas desta inscrição, e não receberá nova convocação para esse curso neste
  Edital.
- **Você não poderá desfazer a renúncia.**
- *(com aceite)* A vaga que você já aceitou em ‹lista›, com aceite registrado em ‹data›, deixa de ser sua.
- O envio de documentos desta convocação se encerra.
- A vaga poderá ser oferecida a outra pessoa, depois que a comissão registrar a renúncia.

**O que não muda**

- Suas outras inscrições continuam: ‹lista nominal›. *(some quando não há outra)*
- Os documentos já enviados continuam guardados, como o Edital prevê.

Depois: "Precisa de ajuda com os documentos ou com o prazo? Fale antes com o atendimento: ‹contato›."

Ações, nesta ordem: **[Voltar sem renunciar]** (principal) e [Continuar e receber o código] (secundária). Ajuda: "Para
confirmar, você usará um código que enviaremos para ‹e-mail parcialmente oculto›. Sem ele, nada é registrado."

## 3. Confirmação

Título: **Confirme a sua renúncia**. "Enviamos um código para ‹e-mail›. Ele serve só para esta renúncia."

- Campo "Código recebido por e-mail" e, ao lado dele, "Não recebeu? Confira a caixa de spam ou peça outro código.". Pedido outro:
  "Enviamos outro código. Use o mais recente."
- Caixa, desmarcada, numa moldura: "Declaro que renuncio, de forma definitiva, à vaga em ‹curso› do Edital ‹nº/ano›, em todas as listas desta
  inscrição, e sei que não poderei desfazer esta renúncia."
- [Voltar sem renunciar], **[Confirmar minha renúncia à vaga]**.

Recusas, sempre terminadas em "Nada foi registrado.":

| Caso | Texto |
|---|---|
| sem declaração | Marque a declaração para confirmar a renúncia. |
| sem código | Digite o código que enviamos para o seu e-mail. |
| código recusado | o texto do cancelamento da inscrição, com a mesma informação de tentativas |
| a situação mudou | A sua situação mudou desde que você abriu esta página. Leia de novo o que acontece antes de confirmar. |

## 4. A renúncia

Uma composição só (UX-2907), nesta ordem:

1. **A conclusão**, num bloco com a marca de confirmação:

   | Situação | Título da página | Bloco |
   |---|---|---|
   | à espera | **Você renunciou a esta vaga** | **Sua renúncia está confirmada.** Você não precisa fazer mais nada. |
   | registrada | **Renúncia registrada** | **A comissão registrou a sua renúncia.** Você não ocupa mais vaga em ‹curso› neste Edital. |
   | encerrada sem registro | **Você renunciou a esta vaga** | **O processo seletivo foi encerrado antes do registro pela comissão.** A sua renúncia continua guardada, com o comprovante. *(sem a marca nem o verde)* |

2. **Os dados**: Perfil de Vaga; Listas; Protocolo da renúncia, em destaque; Renúncia confirmada em ‹data e hora›. São os do
   comprovante, com os mesmos rótulos, lidos do mesmo ato.
3. **[Baixar o comprovante]** e [Acompanhar esta inscrição], secundária. Abaixo, "Enviamos um recibo para os e-mails da sua conta."
   quando o servidor de correio aceitou, ou "O recibo por e-mail não saiu. Baixe o comprovante e guarde-o." quando não. A quem volta
   depois, noutra sessão, nada se diz do recibo.
4. **Andamento da renúncia** (UX-2908):

   | | à espera | registrada | encerrada sem registro |
   |---|---|---|---|
   | **Sua parte** | Feito — você confirmou a renúncia | o mesmo | o mesmo |
   | **Com a comissão** | À espera — falta o registro, que libera a vaga e não depende de você | Feito — a comissão registrou a renúncia em ‹data› | Não foi feito — o processo seletivo foi encerrado antes |

5. **Não foi você?** "Fale logo com o atendimento: ‹contato›. Informe o protocolo da renúncia." Encerrada sem registro: **Ficou com
   dúvida?** "Fale com o atendimento…".

**Sem efeito**: título **A sua convocação voltou a valer**; o prazo da convocação primeiro, em destaque (ou a frase do vencido que a
página já usa); "A comissão decidiu, em ‹data›, que a renúncia de protocolo ‹REN› não tem efeito."; o motivo recolhido em "Fundamento
da decisão"; [Ver a convocação] e [Acompanhar esta inscrição].

**A página da convocação** mostra a mesma composição no lugar do prazo e das pendências, com o fundamento do registro recolhido, quando
houver, e os dados da convocação que se encerrou.

**A lista "Minhas inscrições" e o acompanhamento** dizem "Renúncia à vaga confirmada" ou "Renúncia à vaga registrada". O porquê, no
acompanhamento, com "Nada a fazer." e [Ver a renúncia e o comprovante]:

| Situação | Porquê |
|---|---|
| à espera | Você confirmou a renúncia em ‹data e hora›, protocolo ‹REN›. Falta o registro pela comissão, que não depende de você. |
| registrada | Você confirmou a renúncia em ‹data e hora›, protocolo ‹REN›. A comissão a registrou em ‹data›. |
| encerrada sem registro | Você confirmou a renúncia em ‹data e hora›, protocolo ‹REN›. O processo seletivo foi encerrado antes do registro pela comissão. |

Na gestão, o cartão diz "Renúncia de ‹data›, protocolo ‹REN›: Processo encerrado sem registro".

## 5. Gestão: o cartão

Os três formulários ficam na página da pessoa (`216`), e passam pela conferência do texto que já existe. O botão do registro não pede
campo: leva direto à conferência, onde estão o que muda, o complemento opcional e as caixas de ciência. A decisão sem efeito pede a
hipótese e o motivo na página, e a conferência mostra o texto como a pessoa o lerá.

O passo, antes de qualquer outro, com a ação logo abaixo dele:

> **Próximo passo** A pessoa renunciou à vaga pelo portal em ‹data e hora›, protocolo ‹REN›. A vaga só fica livre depois do registro.
> **[Conferir e registrar a renúncia]** Você vê o que se encerra antes de confirmar.

No fim, como exceção: [Tornar a renúncia sem efeito]. A linha dos documentos diz "Envio de documentos encerrado pela renúncia", e não que
se aguarda documentação. Depois do registro, a situação e o passo dizem "Renúncia registrada", e os dados mantêm o nome do desfecho,
"Desistência expressa".

### Registrar a renúncia

A conferência, nesta ordem:

1. **Conferir a renúncia de ‹nome›**; "Nada foi gravado até aqui."
2. "Depois do registro, a renúncia não pode ser desfeita pelo GPS. Se a pessoa disse que não reconhece a renúncia, não registre: torne-a
   sem efeito."
3. A pessoa e o protocolo da inscrição.
4. **O que a pessoa lê primeiro**: "Renúncia registrada. A comissão registrou a sua renúncia. Você não ocupa mais vaga em ‹curso› neste
   Edital."; e, **recolhido em "Fundamento do registro"**, o fundamento derivado com o complemento (FR-6404 da `156`).
5. **O que muda com a renúncia**, em linhas com rótulo: *Sai destas listas*; *Convocações que se encerram*; *Vaga que fica livre*, com a
   próxima pessoa da fila e "convocá-la é outro ato"; *Não muda*: "As outras inscrições da pessoa e quem já ocupa vaga. Ninguém é
   convocado por este registro."
6. "Complemento do fundamento (opcional)".
7. *(com passagem)* Caixa: "Sei que os dados desta pessoa já saíram do GPS em ‹data› e que o setor precisa ser avisado."
8. *(aceite em outra lista)* Caixa: "Sei que a vaga já aceita em ‹lista› também deixa de valer."
9. **[Registrar a renúncia]**.

### Tornar sem efeito

- Hipótese: "A pessoa não reconhece a renúncia"; "Erro do sistema ou da comissão"; "Decisão administrativa".
- Motivo, obrigatório: "A pessoa poderá ler este motivo no portal."
- "A convocação volta como estava, com o prazo de antes."
- *(prazo vencido)* "O prazo venceu em ‹data›. Para dar prazo novo, corrija a convocação depois desta decisão."

### Depois do aceite

No cartão com aceite ou regularização: [Registrar desistência depois do aceite], secundária. O formulário repete "O que muda" e pede o
fundamento, com a ajuda "Diga como e quando a pessoa se manifestou, por exemplo: por carta, em 10/01/2027.". O mesmo texto de ajuda
aparece no formulário do desfecho quando a espécie é a desistência expressa.

## 6. Outros lugares da gestão

| Lugar | Texto |
|---|---|
| "O que fazer agora" e Minhas atividades | Registrar a renúncia à vaga · ‹n› à espera desde ‹data› |
| Lote do não atendimento | ‹n› com renúncia à espera de registro |
| Confirmação de encerrar | ‹n› renúncia(s) à vaga à espera de registro. Depois de encerrar o Processo, não será possível registrá-la(s), e a vaga continuará contada como ocupada. |
| Convocar por outra lista | ‹Nome› renunciou à vaga pelo portal. Registre a renúncia antes de convocar. |
| Convocar quem desistiu | ‹Nome› desistiu da vaga neste curso em ‹data› e não pode ser convocado de novo. |
| Desistência anterior à regra | ‹Nome› teve desistência registrada em ‹data›, na lista ‹lista›. Confirme com a pessoa antes de convocar. |
| Formalização e arquivo de matrícula | Renúncia à vaga à espera de registro |

O gênero das frases segue o recurso neutro que cada tela já usa; onde não houver, a frase se reescreve sem marca de gênero.

## Redação anterior das seções 1 a 4, preservada

De 22/12/2026, até o refinamento de 23/12/2026.

- **1.** Seção aberta no fim, com o título "Não vai ocupar esta vaga?", a frase, a ajuda ("Precisa de ajuda com os documentos ou com o
  prazo?…") e o botão "Desistir desta vaga", nesta ordem, sem cor de alerta. Nenhuma menção junto da consequência.
- **2.** Abertura: "Renunciar é abrir mão da vaga de forma definitiva." Listas e convocações em linhas separadas, sempre. Seis itens,
  com "Você não receberá nova convocação para esse curso neste Edital." e "Depois do registro pela comissão, a vaga pode ser
  oferecida a outra pessoa, em outro ato." em itens próprios. "Se você quer continuar com a vaga já aceita, não renuncie." no fim do
  último item. Ajuda: "Enviaremos um código para ‹e-mail parcialmente oculto›."
- **3.** Reenvio do código depois do botão final, sem aviso de que outro saiu. Declaração sem moldura.
- **4.** Um parágrafo por situação:
  - à espera: "Renúncia confirmada em ‹data e hora›, protocolo ‹REN›. Ela espera o registro da comissão. Você não precisa fazer mais
    nada.";
  - registrada: "Você renunciou em ‹data e hora›, protocolo ‹REN›. A comissão registrou a renúncia em ‹data›. Você não ocupa mais vaga
    em ‹curso› neste Edital.";
  - encerrada: "Você renunciou a esta vaga em ‹data e hora›, protocolo ‹REN›. O processo seletivo foi encerrado antes do registro pela
    comissão. Em caso de dúvida, fale com o atendimento: ‹contato›.";
  - depois, [Baixar o comprovante], a frase do recibo aceito e "Não foi você? Fale logo com o atendimento: ‹contato›.".

  A página da convocação repetia o parágrafo e levava a esta por "Ver a renúncia e o comprovante".

## Redação anterior da seção 5, preservada

De 22/12/2026, até a implementação do refinamento da gestão em 26/12/2026.

> Os três formulários ficam no próprio cartão, como o do desfecho hoje, e passam pela conferência do texto que já existe. O botão do
> registro não pede campo: leva direto à conferência, onde estão o que muda, o complemento opcional e as caixas de ciência. A decisão
> sem efeito pede a hipótese e o motivo no cartão, e a conferência mostra o texto como a pessoa o lerá.
>
> Passo, antes de qualquer outro:
>
> > **Renúncia à vaga pelo portal**
> > ‹Nome› renunciou em ‹data e hora›, protocolo ‹REN›. A vaga só fica livre depois do registro.
> > **[Registrar a renúncia]** [Tornar sem efeito]
>
> **Registrar a renúncia**
>
> - **O que muda**: as convocações que se encerram, por lista; as listas de que a pessoa sai; as vagas que ficam livres e em que lista.
> - **O que não muda**: as outras inscrições; quem já ocupa vaga; "Ninguém é convocado por este registro. A próxima pessoa da lista é
>   ‹nome›; convocá-la é outro ato."
> - Fundamento derivado, em leitura, e "Complemento (opcional)".
> - "Depois do registro, a renúncia não pode ser desfeita pelo GPS. Se a pessoa disse que não reconhece o ato, torne-a sem efeito."
> - *(com passagem)* Caixa: "Sei que os dados desta pessoa já saíram do GPS em ‹data› e que o setor precisa ser avisado."
> - *(aceite em outra lista)* Caixa: "Sei que a vaga já aceita em ‹lista› também deixa de valer."
>
> Na conferência, a prévia do que a pessoa lerá.
