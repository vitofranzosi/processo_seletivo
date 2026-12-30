# Auditoria do Requerimento em etapas, 29/12/2026

Da [spec 246](../../specs/246-requerimento-em-etapas/spec.md), no sistema real, com um navegador de verdade. Os dados são fictícios. As capturas são da versão com o [refino visual](../refino-visual-do-requerimento-2026-12-29/LEIAME.md), do mesmo dia.

## Antes e depois

![Celular: a página original e as quatro etapas](comparativo-celular.jpg)

![Computador: a página original e as quatro etapas](comparativo-desktop.jpg)

| No celular de 375 × 812 | Original | Em etapas |
|---|---|---|
| Altura | 5,5 telas | 2,4 · 1,2 (1,6 com o endereço) · 1,8 · 2,6 na conferência |
| Primeira pergunta | depois de uma tela inteira | na primeira tela |
| O que falta | uma lista no topo | "Falta" no campo e o total junto do botão |
| Quanto falta | não se vê | "Etapa 2 de 4" |
| O que está salvo | uma frase no fim | "Respostas salvas às 17h35", a cada passo |
| Conferir antes de enviar | não havia | sim, com *Editar* em cada parte |
| Depois de enviar, na convocação | página do enviado, sem o próximo passo | a convocação, que diz o que vem depois |

A captura original é da inscrição, e as novas, da convocação: o cabeçalho e os dados da pessoa diferem. As etapas custam três toques a mais, os de *Continuar*. O refino deixou dados pessoais e renda mais altos no celular do que a primeira versão em etapas, pelos títulos dos assuntos e pelas faixas à vista (D-011).

## Os seis casos

| Caso | O que se viu até o fim | Capturas |
|---|---|---|
| Na inscrição | parte a parte, conferência sem aceite recusada no próprio campo, envio, volta à inscrição com *Revisar inscrição* à vista | [celular](celular-inscricao.jpg) · [computador](desktop-inscricao.jpg) |
| Depois da convocação | cada parte vazia, com faltas e respondida; CEP achado e desconhecido; atendimento aberto; conferir, editar e enviar | celular [1](celular-convocacao-1.jpg) e [2](celular-convocacao-2.jpg) · computador [1](desktop-convocacao-1.jpg) e [2](desktop-convocacao-2.jpg) |
| Retomada | salvar e sair, voltar noutro navegador na parte certa, data que não existe | [celular](celular-retomada.jpg) · [computador](desktop-retomada.jpg) |
| Mudar o já enviado | nada vale até *Enviar atualização*; o valor de antes ao lado do novo | [celular](celular-atualizacao.jpg) · [computador](desktop-atualizacao.jpg) |
| Menor de 18 anos | a quinta etapa, a emancipação, e a assinatura que ainda falta depois do envio | [celular](celular-menor.jpg) · [computador](desktop-menor.jpg) |
| Estrangeiro | o país entra, a UF sai, a cidade se escreve | [celular](celular-estrangeiro.jpg) · [computador](desktop-estrangeiro.jpg) |

## Quando algo falha

![Sem internet, sessão vencida e duas janelas](falhas.jpg)

| Situação | O que acontece |
|---|---|
| Sem internet, ou servidor com erro | a página fica com as respostas e diz para tentar de novo |
| Gravou, e a resposta se perdeu | tentar de novo segue adiante, sem acusar outra janela |
| Sessão vencida | a página fica; entra-se noutra janela, e o mesmo botão salva |
| Outra janela gravou no meio | nada se sobrescreve; a pessoa escolhe entre as duas versões |
| Outra janela já enviou | a página diz isso e leva ao que foi enviado |
| Dois toques, ou envio repetido | um envio só, sem erro |
| Voltar e atualizar no navegador | a mesma parte, com o que está salvo |
| Sair com resposta por salvar | o navegador pede confirmação, e só nesse caso |
| Prazo vencido com a página aberta | a recusa aparece, e as respostas ficam na tela |

## O que a auditoria achou, e foi corrigido

- O nome grudava no CPF, e na conferência do celular um rótulo longo deixava uma sílaba por linha para a resposta.
- Uma data inexistente era recusada sem que a frase aparecesse.
- *Voltar* do navegador abria a parte seguinte, e não a anterior.
- Quem preenchia só pelo teclado passava reto pela cidade, ainda fechada.
- "Faltam 4 respostas" continuava ali depois de a pessoa se declarar emancipada.
- A revisão de código achou mais cinco casos, todos com teste: envio por outra janela, recusa dentro de parte fechada, CEP incompleto apagado, falso conflito e recusa muda.
- No refino, mais três foram corrigidos: o cabeçalho sem o nome do Processo, linhas de campos desalinhadas entre 1024 e 1150 px, e a renda declarada antes da `242` lida como se fosse por pessoa.

## Acessibilidade

Conferido em cada tela, a 320, 375 e 1366 px: nome em todo campo, descrição que existe, contraste mínimo de 4,5 e nenhuma rolagem lateral. O alinhamento das linhas tem teste em cinco larguras, de 320 a 1920 px. O percurso inteiro se faz só com o teclado, e há teste disso. Sem script, a pessoa também conclui.

## O que ficou por fazer

- **Leitor de tela com uma pessoa que o use.** Aqui se conferiu o que ele lê, e não o uso.
- **Três pessoas que nunca viram a página**, no celular delas.
- **Firefox e Safari.** A suíte roda só no Chromium.
- **Calculadora de renda**, adiada por decisão do usuário.
