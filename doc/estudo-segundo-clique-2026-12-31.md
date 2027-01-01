# Estudo: o segundo clique em "Inscrever-se"

*31/12/2026. Só estudo e protótipo: nada do portal mudou.*

## O que acontece hoje

Quem se inscreve pela primeira vez clica em "Inscrever-se nesta vaga", confirma o e-mail, preenche "Seus dados", toca em "Continuar" e **volta à página da vaga, onde precisa clicar em "Inscrever-se nesta vaga" de novo**.

Conferi no celular. O retorno é melhor do que parecia: a página abre já na vaga certa, marcada como "vaga indicada", com a frase "Para abrir sua inscrição nesta vaga, toque em 'Inscrever-se nesta vaga'", e o botão aparece na primeira tela. O que sobra é o problema de sentido: **a pessoa repete, com as mesmas palavras, o pedido que já tinha feito**, e entre a frase e o botão ficam a descrição e os requisitos, que crescem com a vaga.

**Quantas param ali, ninguém sabe.** É a linha "Completaram 'Seus dados' e não abriram a inscrição" da [spec 266](../specs/266-jornada-de-inscricao/spec.md).

## Por que o clique existe

Abrir inscrição é ato registrado. Se a volta da identificação a abrisse sozinha, um endereço compartilhado criaria inscrição em nome de quem só se identificou. O que precisa ser preservado é **um gesto que diga o que vai acontecer**, e não o lugar dele.

## As alternativas

![Hoje, à esquerda; a tela intermediária, no meio; o botão que já abre, à direita](estudo-segundo-clique-2026-12-31/telas-lado-a-lado.png)

| | Toques depois dos dados | O que muda | Contra |
|---|---:|---|---|
| Hoje | 2 | — | repete o pedido |
| A. Tela "Seus dados foram guardados", com "Continuar para a inscrição" | 2 | o segundo toque ganha sentido | continua sendo uma tela a mais, que só pede para continuar. O portal já teve uma assim, "Tudo certo", e a tirou por isso |
| **B. O botão de "Seus dados" passa a dizer "Guardar e abrir minha inscrição"** | **1** | **o gesto e a consequência no mesmo lugar** | a pessoa não relê a vaga antes de abrir |

## Recomendo a B

- **A vontade continua explícita.** O botão diz o que faz, a frase acima dele nomeia a vaga e lembra que nada é enviado ainda, e o ato continua sendo um envio da própria pessoa.
- **O endereço compartilhado continua inofensivo.** Ele leva até o formulário, com a vaga nomeada, e não passa dali sem o toque.
- **Abrir por engano custa pouco.** É rascunho: não conta no limite de inscrições nem é enviado.
- **Se a vaga fechou no meio do caminho**, os dados ficam guardados e a pessoa volta à página da vaga, que já explica.

**Alcance:** só quem passa por "Seus dados" a caminho de uma vaga. Quem já tem o cadastro completo confirma o código e cai na página da vaga, como hoje; para essas, a medição dirá se vale mudar.

## O que falta decidir

**Mudar já, ou medir antes?** Ainda não há processo em produção, então esperar a medida deixaria a dificuldade no primeiro Edital real só para contá-la. Recomendo mudar antes, como spec própria e pequena, e mostrar as duas versões a três ou quatro pessoas de fora do projeto.
