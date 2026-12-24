# Verificação: O Requerimento de Matrícula no setor da formalização

Feita em 24/12/2026, no navegador, sobre o Edital fictício da auditoria (dois cursos, uma pessoa designada por curso).

| O que se fez | O que se viu |
|---|---|
| Abrir a definição como a presidência | A opção é a última, desmarcada, com o que leva e o que fica de fora |
| Incluir, com motivo | Versão nova; as três pessoas já exportadas voltaram a *A exportar*, com a razão |
| Abrir uma pessoa como a designada | *Declarado*, com *Ver* e *Baixar*, no leitor ao lado |
| Exportar a pessoa e abrir o pacote | O PDF na pasta dela, com o nome completo; a relação diz *declarado pela pessoa; sem conferência* |
| Ler o PDF | Uma página, com o que a pessoa declarou, sem os três dados sensíveis, e a nota que diz isso |
| Tentar o endereço com outros papéis | Presidência e Exportador: 403. Designada para o outro curso: 404 |
| 1280 e 375 px | Sem rolagem lateral |
| Gerar e conferir 40 Requerimentos | 0,06 segundo, muito abaixo dos 30 da SC-5964 |

## O que os testes corrigiram

- A spec supunha que a pessoa aceita podia atualizar o Requerimento. Não pode: a `189` só o permite numa chamada em aberto. A
  história foi reescrita, e o caso real, uma chamada nova, está testado.
- O PDF saía em duas páginas, com um campo só na segunda. Cabe em uma.

## Capturas

- [Definição](capturas/definicao-1280.jpg) e [a 375 px](capturas/definicao-375.jpg)
- [Relação](capturas/lista-1280.jpg) e [a 375 px](capturas/lista-375.jpg)
- [Pessoa](capturas/pessoa-1280.jpg), num navegador sem leitor de PDF, que oferece a aba própria
- [O PDF, com dados fictícios](capturas/requerimento-ficticio.pdf)

## O que falta

- **A P-1**: o Registro Acadêmico dizer se precisa de cor ou raça, necessidade específica ou renda.
- **O veraPDF**, que só o CI roda. Localmente, as conferências do PDF/A passam.
- **A suíte inteira**, que fica para o CI.
