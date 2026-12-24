# Contrato das mensagens

Texto puro e HTML dizem as mesmas frases. O HTML do aviso é a moldura comum (`correio/aviso.html`), composta do texto
congelado. O quadro de destaque do prazo, que o [protótipo](../../../doc/auditoria-atendimento-da-convocacao-2026-12-23/prototipos/9-email-externo.html)
mostra, entra na moldura como bloco próprio, reconhecido pelas linhas *"Prazo para atender:"* e *"Prazo válido para
atender:"*.

## 1. O aviso da convocação publicada

**Assunto:** `‹instituição› · Convocação no ‹Edital›: prazo até ‹dd/mm›` · sem vencimento, sem a parte do prazo.

```text
Você tem uma convocação no ‹Edital›, para ‹curso›.
‹Processo seletivo›

‹o que fazer›

Prazo para atender: até ‹dia da semana›, ‹data›, às ‹hora›.

Veja a sua convocação e como atender: ‹link›

Como entrar: informe o seu e-mail na tela de acesso e digite o código de seis dígitos que enviaremos numa mensagem separada.

—
A convocação oficial é a ‹Nª publicação de convocados›, de ‹data›: ‹endereço›
Este aviso não a substitui. O prazo é o da convocação, conforme o Edital, e não muda com o recebimento deste e-mail.
Em caso de dúvida, fale com ‹contato›.

‹assinatura› — Seleções
Esta mensagem é automática; não responda.
```

Publicação externa: *"A convocação oficial está publicada em ‹referência›."* Sem vencimento: *"O prazo para atender é o que o
Edital publica."*

### ‹o que fazer›

| O que a convocação pede | Texto |
|---|---|
| documentos e Requerimento | *Ela pede documentos e o Requerimento de Matrícula, que você envia pela sua área do candidato.* |
| só documentos | *Ela pede documentos, que você envia pela sua área do candidato.* |
| só Requerimento | *Ela pede o Requerimento de Matrícula, que você preenche pela sua área do candidato.* |
| orientação do ato | *‹o que fazer›* · *Quando: ‹…›* · *Onde: ‹…›*, uma linha cada. Depois dos anteriores, se houver, com *"Por outro meio:"*. Havendo mais: *O que levar e outras instruções estão na sua convocação.* |
| só documento opcional | *Ela só pede documento opcional, que você pode enviar pela sua área do candidato.* |
| o que se pedia já veio da inscrição, ou já foi enviado | *O que ela pede pelo portal você já enviou. A comissão ainda vai concluir a análise.* |
| nada | *Ela não pede envio pelo portal. Veja na sua convocação o que o Edital diz.* |

*(Emenda de 23/12/2026)* Antes da linha da tabela, o e-mail diz ***Seu próximo passo: ‹título›***, o mesmo da página, sem as contagens do
dia: *enviar documentos*, *preencher e enviar o Requerimento de Matrícula*. Na linha *nada*, com o tipo *Nada a fazer*: *Você não precisa
fazer nada. A comissão registra o resultado, que aparece na sua convocação*, e o assunto não traz prazo. Sem ninguém ter dito:
*Pergunte à equipe de seleção como atender: ‹contato›.*

## 2. O aviso da correção

**Assunto:** `‹instituição› · Convocação corrigida no ‹Edital›: prazo válido até ‹dd/mm›`

Só quando alguma convocação anterior da cadeia já tinha sido comunicada. Senão, sai o inicial. A primeira frase vira:

```text
Sua convocação no ‹Edital›, para ‹curso›, foi corrigida. Vale o que está nesta mensagem.
‹A informação anterior, da ‹Mª publicação de convocados›, de ‹data›, não vale mais.›
```

Publicação anterior fora do GPS: *"A informação publicada em ‹referência› não vale mais."* Mudou o prazo, comparado em
minutos: *"O prazo anterior era até ‹data›, às ‹hora›."* Já havia envio pelo GPS: *"O que você já enviou continua
valendo."* O prazo diz *"Prazo válido para atender:"*. O motivo da correção não entra.

## 3. A mensagem individual (`019`, `121`)

É a convocação, e não ganha a frase *"este aviso"*. Mudam duas partes, na inicial e na correção:

- **O que fazer** sai da tabela acima. A frase *"As instruções estão na sua área do candidato"* deixa de existir.
- **A ressalva**, sem pedido pelo GPS: *"Esta convocação ainda não é o resultado: a comissão o registra depois."*

O resumo do modelo gravado em cada comunicação muda, como em toda mudança desses arquivos.

## 4. O que nenhuma mensagem diz

*Recebido*, *lido*, *entregue*; *contado de*; *vaga garantida*; a lista, a modalidade ou a posição; o nome, o CPF ou o
protocolo; o nome de documento; o motivo da correção. Vale para o texto do sistema: a orientação é da comissão, já é pública e
entra como foi escrita.
