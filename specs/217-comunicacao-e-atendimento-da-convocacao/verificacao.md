# Verificação

*23/12/2026, contra PostgreSQL e no navegador, com dados fictícios. Nada foi publicado nem enviado de verdade.*

| Tela | Captura |
|---|---|
| Entregar pessoalmente | [celular](capturas/presencial-375.jpg) · [computador](capturas/presencial-1280.jpg) |
| Levar o que falta | [computador](capturas/a-levar-1280.jpg) |
| Tudo recebido | [celular](capturas/recebida-375.jpg) |
| Por outro canal | [celular](capturas/outro-canal-375.jpg) |
| Nada a fazer | [celular](capturas/nada-375.jpg) |
| Registrar o recebimento, na gestão | [computador](capturas/recebimento-1280.jpg) |

- **Suíte inteira:** 27.984 passaram, 35 pulados e 1 falhou, depois do code review. A falha era do próprio teste, que imitava a leitura do
  atendimento sem um campo novo: corrigido, e o arquivo dele, rodado de novo, passou.
- **Navegador:** seis situações em 320, 375, 768 e 1280 px, sem script, sem rolagem horizontal e sem campo de arquivo; a lista do que
  levar alcançada pelo teclado; o recebimento em dois cliques.
- **Os seis modelos** submetem sem impedimento desta spec, e a página de cada um diz a resposta do mapa.

## O que mudou em relação ao desenho

- **As respostas são campos soltos** no conteúdo publicado (`callVenue`, `callVenueAddress`, `callAttendance`,
  `callAttendanceEventId`), e não objetos: a Retificação os alcança como já alcança a forma de comunicar.
- **Em *Pelo GPS* a comissão não acrescenta nada**, como em *Nada a fazer*: o que ela tem a dizer cabe no complemento do fundamento.
- **A entrega fora do portal é *não dá para saber* mesmo com o Requerimento por enviar.** Quem levou os documentos ao balcão atendeu, e o
  lote do não atendimento lhe tiraria a vaga. Prevalece a FR-12054 sobre a nota da D-008.
- **Contradição só se acusa no Perfil que convoca.**
- **O título da relação publicada sai do Perfil inteiro**, para não revelar a modalidade de ninguém; o da página e o do e-mail, do que
  falta àquela pessoa.
- **O arquivo da inscrição que a comissão recusou entra no recebimento.** Sem isso, quem levasse outro no lugar dele não podia ser aceito.
- **O documento de alguns casos pode ser registrado como falta**, escrevendo o que faltou.

## O code review

Leitura do diff inteiro das entregas A2, B e C da `214` e das três da `217`. Oito achados, todos corrigidos: três importantes — os dois
últimos itens acima e o e-mail de correção que mandava voltar ao local quem já tinha entregado tudo — e cinco de texto e de tela.

## O que não foi conferido

- Leitor de tela, zoom de 200%, Outlook e Gmail.
- Compreensão por pessoas (T085) e a revisão de domínio dos modelos (T071), que é do usuário.
- **Edital que manda publicar em dois sites**, e **se o balcão vai mesmo registrar**: perguntas abertas da spec.
