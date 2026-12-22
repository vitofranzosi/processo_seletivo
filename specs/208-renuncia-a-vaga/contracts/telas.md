# Contrato: as telas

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

Seção no fim, depois de tudo:

> **Não vai ocupar esta vaga?**
> Você pode desistir dela. É uma decisão definitiva: antes de confirmar, você verá o que muda.
> Precisa de ajuda com os documentos ou com o prazo? Fale antes com o atendimento: ‹contato›.
> [Desistir desta vaga]

Com aceite registrado: "Você já aceitou esta vaga e ainda pode desistir dela. É uma decisão definitiva: antes de confirmar, você
verá o que muda."

Sem oferta por idade ou por passagem:

> **Não vai ocupar esta vaga?**
> Neste caso, a desistência é tratada diretamente com o atendimento: ‹contato›.

## 2. Consequências

Título: **Renunciar à vaga**. Abertura:

> Renunciar é abrir mão da vaga de forma definitiva. Nada foi registrado ainda.

Quadro com a seleção, o curso, o protocolo da inscrição e as listas em que ela concorre. Com mais de uma convocação alcançada, ele as
nomeia: ‹lista› (‹n›ª chamada).

**O que acontece se você renunciar**

- Você deixa de concorrer à vaga em **‹curso›**, em todas as listas desta inscrição: ‹listas›.
- Você não receberá nova convocação para esse curso neste Edital.
- **Você não poderá desfazer a renúncia.**
- O envio de documentos desta convocação se encerra.
- Depois do registro pela comissão, a vaga pode ser oferecida a outra pessoa, em outro ato.
- *(com aceite)* A vaga que você já aceitou em ‹lista›, com aceite registrado em ‹data›, deixa de ser sua.
- *(aceite numa lista e convocação em outra)* A renúncia vale também para a convocação em ‹lista›. **Se você quer continuar com a
  vaga já aceita, não renuncie.**

**O que não muda**

- Suas outras inscrições continuam: ‹lista nominal›. *(some quando não há outra)*
- Os documentos já enviados continuam guardados, como o Edital prevê.

Depois: "Precisa de ajuda com os documentos ou com o prazo? Fale antes com o atendimento: ‹contato›."

Ações, nesta ordem: **[Voltar sem renunciar]** (principal) e [Continuar e receber o código] (secundária). Ajuda: "Enviaremos um
código para ‹e-mail parcialmente oculto›."

## 3. Confirmação

Título: **Confirme a sua renúncia**. "Enviamos um código para ‹e-mail›. Ele serve só para esta renúncia."

- Campo "Código recebido por e-mail".
- Caixa, desmarcada: "Declaro que renuncio, de forma definitiva, à vaga em ‹curso› do Edital ‹nº/ano›, em todas as listas desta
  inscrição, e sei que não poderei desfazer esta renúncia."
- [Voltar sem renunciar], **[Confirmar minha renúncia à vaga]**, e o reenvio do código, com a espera.

Recusas, sempre terminadas em "Nada foi registrado.":

| Caso | Texto |
|---|---|
| sem declaração | Marque a declaração para confirmar a renúncia. |
| sem código | Digite o código que enviamos para o seu e-mail. |
| código recusado | o texto do cancelamento da inscrição, com a mesma informação de tentativas |
| a situação mudou | A sua situação mudou desde que você abriu esta página. Leia de novo o que acontece antes de confirmar. |

## 4. A renúncia

| Situação | Título | Texto |
|---|---|---|
| à espera | **Você renunciou a esta vaga** | Renúncia confirmada em ‹data e hora›, protocolo ‹REN›. Ela espera o registro da comissão. Você não precisa fazer mais nada. |
| registrada | **Renúncia registrada** | Você renunciou em ‹data e hora›, protocolo ‹REN›. A comissão registrou a renúncia em ‹data›. Você não ocupa mais vaga em ‹curso› neste Edital. |
| sem efeito | **A sua convocação voltou a valer** | A comissão decidiu, em ‹data›, que a renúncia de protocolo ‹REN› não tem efeito. ‹prazo da convocação, ou a frase do vencido que a página já usa› |

Nas duas primeiras: [Baixar o comprovante], "Enviamos um recibo para os e-mails da sua conta." só quando o servidor de correio
aceitou, e "Não foi você? Fale logo com o atendimento: ‹contato›.". Na terceira, o motivo fica recolhido em "Fundamento da decisão".

A página da convocação mostra a mesma situação no topo, no lugar do cartão do prazo e das pendências, com o caminho para esta. A
lista "Minhas inscrições" e o acompanhamento dizem "Renúncia à vaga confirmada" ou "Renúncia à vaga registrada".

Com o Processo encerrado e a renúncia à espera: "Você renunciou a esta vaga em ‹data e hora›, protocolo ‹REN›. O processo seletivo
foi encerrado antes do registro pela comissão. Em caso de dúvida, fale com o atendimento: ‹contato›."

Na gestão, o cartão diz "Renúncia de ‹data›, protocolo ‹REN›: Processo encerrado sem registro".

## 5. Gestão: o cartão

Os três formulários ficam no próprio cartão, como o do desfecho hoje, e passam pela conferência do texto que já existe. O botão do
registro não pede campo: leva direto à conferência, onde estão o que muda, o complemento opcional e as caixas de ciência. A decisão
sem efeito pede a hipótese e o motivo no cartão, e a conferência mostra o texto como a pessoa o lerá.

Passo, antes de qualquer outro:

> **Renúncia à vaga pelo portal**
> ‹Nome› renunciou em ‹data e hora›, protocolo ‹REN›. A vaga só fica livre depois do registro.
> **[Registrar a renúncia]** [Tornar sem efeito]

### Registrar a renúncia

- **O que muda**: as convocações que se encerram, por lista; as listas de que a pessoa sai; as vagas que ficam livres e em que lista.
- **O que não muda**: as outras inscrições; quem já ocupa vaga; "Ninguém é convocado por este registro. A próxima pessoa da lista é
  ‹nome›; convocá-la é outro ato."
- Fundamento derivado, em leitura, e "Complemento (opcional)".
- "Depois do registro, a renúncia não pode ser desfeita pelo GPS. Se a pessoa disse que não reconhece o ato, torne-a sem efeito."
- *(com passagem)* Caixa: "Sei que os dados desta pessoa já saíram do GPS em ‹data› e que o setor precisa ser avisado."
- *(aceite em outra lista)* Caixa: "Sei que a vaga já aceita em ‹lista› também deixa de valer."

Na conferência, a prévia do que a pessoa lerá.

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
