# Auditoria: a inscrição está boa o bastante para o primeiro Edital?

*01/01/2027, segunda rodada. Vale para o código com as entregas 275 a 283 juntas; da 275 à 279, já estão na `main`. [Protótipo da simplificação](auditoria-excelencia-da-inscricao-2027-01-01/prototipo.html) · [Roteiro de teste com pessoas](auditoria-excelencia-da-inscricao-2027-01-01/roteiro-de-teste-com-pessoas.md)*

## A resposta

**Recomendo encerrar esta frente e mostrar a inscrição a pessoas.** O que dava para achar lendo código, medindo e simulando foi achado e, no que dependia só do sistema, corrigido. O que falta ou é decisão, ou só aparece com gente usando o próprio celular.

| Tipo de Edital | Está pronto? |
|---|---|
| Sem documento na inscrição (chamada pública) | **Sim**, com as entregas na `main` e o teste com três a cinco pessoas |
| Com dois documentos (bolsista) | **Quase.** Falta recusar PDF que não abre |
| Com seis a dez documentos (sorteio e títulos) | **Ainda não.** Falta o mesmo, e a foto do documento ainda precisa virar PDF fora do GPS |

## O que foi resolvido

| O problema | A entrega | Situação |
|---|---|---|
| Os dados pedidos pelo Edital **se perdiam** ao recarregar, editar ou trocar de aplicativo | 280: ficam em "Sua inscrição" e se guardam ao sair do campo. A revisão só confere | [#872](https://github.com/vitofranzosi/processo_seletivo/pull/872) |
| A data de nascimento era pedida duas vezes, e **as duas podiam ser diferentes** | 281: o Edital pode declarar que usa a do cadastro. A pessoa a vê e corrige antes de enviar | [#873](https://github.com/vitofranzosi/processo_seletivo/pull/873) |
| Depois de enviar, a pessoa caía em **5,5 telas de códigos** | 282: sucesso, protocolo e as duas ações na primeira tela | [#874](https://github.com/vitofranzosi/processo_seletivo/pull/874) |
| No iPhone, faltando marcar uma opção, **"Revisar inscrição" não fazia nada que se visse** | 283 | [#876](https://github.com/vitofranzosi/processo_seletivo/pull/876) |
| Com a página a 200%, ela rolava para o lado | 283 | [#876](https://github.com/vitofranzosi/processo_seletivo/pull/876) |
| A revisão aceitava -5 meses e o ano 200; um número grande derrubava o envio | 278 | na `main` |
| Sessão vencida dava "Recurso não encontrado"; nenhuma tela dizia o prazo | 279 | na `main` |
| Arquivos e telefone perdidos; o toque a mais em "Anexar" | 275 | na `main` |
| A concorrência num seletor só com nomes | 276 | na `main` |

Nenhuma regra de concorrência, classificação ou documento mudou. A coleta de métricas continua desligada em produção.

## Antes e depois

![Depois de enviar e no fim da revisão, antes e agora](auditoria-excelencia-da-inscricao-2027-01-01/antes-e-depois.png)

**Altura, em telas de celular, nos seis modelos do GPS**

| Modelo | Documentos | Depois de enviar | Campos a preencher na revisão |
|---|---:|---:|---:|
| Chamada pública por sorteio | 0 | 3,0 → **1,7** | 0 → 0 |
| Bolsista por carta e entrevista | 2 | 3,5 → **1,8** | 3 → **0** |
| Ingresso por sorteio, sem reserva | 6 | 4,4 → **1,7** | 0 → 0 |
| Ingresso por sorteio, com reserva | 7 | 4,7 → **1,6** | 0 → 0 |
| Cadastro por títulos, com reserva | 8 | 5,2 → **1,7** | 2 → **0** |
| Ingresso por títulos, com reserva | 10 | 5,5 → **1,5** | 2 → **0** |

"Documentos" conta os de quem escolhe a última reserva da lista. "Sua inscrição" cresceu de meia a uma tela nos três modelos que pedem dados, porque eles vieram para lá.

**Toques, antes → agora**

| | 0 documentos | 1 | 2 | 6 |
|---|---:|---:|---:|---:|
| Primeiro acesso | 16 → **15** | 20 → **18** | 24 → **21** | 40 → **33** |
| Cadastro incompleto | 16 → **15** | 20 → **18** | 24 → **21** | 40 → **33** |
| Completo, desconectada | 12 → **10** | 16 → **13** | 20 → **16** | 36 → **28** |
| Completo, conectada | 7 → **6** | 11 → **9** | 15 → **12** | 31 → **24** |

Celular e computador deram o mesmo número. **Só na `main`**, sem a 275 e a 276, a única melhora é um toque a menos para quem está desconectada.

Os toques são os mesmos da primeira rodada: nenhuma das entregas novas acrescentou passo. Quem tem cadastro e está desconectada faz uma tela a menos. E há perto de 190 palavras a menos para ler, com dois documentos.

## O que foi testado, e como

| Como | O quê | Resultado |
|---|---|---|
| **Testes automáticos**, no Chromium | cada entrega, em 375 e 1280 pixels | passam; a suíte inteira fica com a CI de cada PR |
| **Janela pequena simulada** | 320, 200 e 188 pixels, conexão lenta, sem internet | certo, depois da 283 |
| **Simulador de iPhone**, com o Safari | o caminho inteiro, duas vezes, à mão | dois defeitos, corrigidos na 283 |
| **Firefox 162**, no computador | o caminho inteiro, com impressão | certo |
| **Aparelho de verdade** | nada desta rodada | **falta** |
| **Pessoas** | nada | **falta** |

No simulador: link de campanha, teclados, calendário, máscaras, arquivo escolhido em Arquivos, recarregar, sair para outro aplicativo com o campo aberto, sessão vencida, envio, conclusão, PDF aberto e página a 200%. Com a sessão vencida, a pessoa entra de novo e volta à inscrição, com tudo guardado.

**Uma limitação do Safari, e não do GPS:** com o teclado aberto, a parte de baixo de um botão encostado na barra do navegador responde à barra. A parte de cima funciona.

### A conferência depois do merge

Em 01/01/2027, às 18h, com as entregas 275 a 279 na `main`, repeti a jornada inteira em duas versões: a `main` (`59d5330c6`) e ela somada aos #872, #873, #874 e #876.

| | Na `main` | Com os quatro PRs |
|---|---|---|
| 32 inscrições, de 0 a 6 documentos, no celular e no computador | todas enviadas | todas enviadas, com os mesmos toques |
| Os seis modelos do GPS, do catálogo ao acompanhamento | todos | todos, sem campo na revisão |
| 23 situações difíceis | certas, com as falhas conhecidas abaixo | certas, menos o PDF cortado e "Seus dados" recarregado |

**As entregas funcionam juntas, e nada segura o merge.** Na `main`, sem os quatro PRs, ainda se perdem os dados do Edital ao recarregar a revisão, e a página ampliada a 200% ainda rola para o lado.

## O que depende de você

| | Recomendo | Por quê |
|---|---|---|
| **1. PDF que não abre** | recusar o que nenhum leitor abre ou pede senha, e avisar na dúvida | Hoje o GPS aceita um PDF cortado ao meio, e a comissão só descobre depois. Nenhum dos 198 arquivos bons foi recusado, e não há biblioteca nova. [Estudo](estudo-integridade-dos-pdfs-2027-01-01.md) |
| **2. Requisitos repetidos em cada vaga** | a opção B do [protótipo](auditoria-excelencia-da-inscricao-2027-01-01/prototipo.html) | De 7,1 para 5,4 telas com cinco vagas iguais, e de 9,4 para 6,8 com sete. O primeiro botão não sai do lugar |
| **3. Lista de documentos** | a proposta do protótipo | "Somente PDF, até 10 MB" aparece uma vez, e não dez. De 6,8 para 5,3 telas |
| **4. Data de nascimento errada depois do primeiro envio** | um ato do Gestor, com motivo e trilha | A data congela com o CPF, e hoje a equipe não tem onde corrigi-la. Com a 281, isso passa a pesar |
| **5. Modelos do GPS com a data do cadastro** | lançar versões novas dos três, depois do item 4 | Até lá, eles continuam a pedir a data à mão, e a Revisão avisa |

**Sobre a opção B.** A primeira vaga aparece inteira. As outras, quando são mesmo iguais, dizem "Mesmos requisitos e documentos" e abrem com um toque. Havendo qualquer diferença, nada se recolhe. Quem chega pelo link de uma vaga a encontra aberta. A opção A, um bloco único no alto, é mais curta (4,9), mas empurra o primeiro botão para baixo no computador e tira os requisitos do cartão de quem chega pelo link. O ganho só existe em Edital com várias vagas iguais: dois dos seis modelos, os de ingresso com reserva.

## O que depende da instituição

| | De quem | Onde |
|---|---|---|
| CPF, quitação eleitoral, certidão e Requerimento precisam ir na inscrição? | Cefor | [inventário](inventario-de-documentos-dos-modelos-2027-01-01.md), com oito perguntas |
| Os textos que explicam cada reserva | Cefor | [tabela para validar](textos-das-modalidades-para-validacao-2027-01-01.md) |
| **Por onde a pessoa indígena envia a declaração da comunidade?** O Edital exige, e a tela não tem onde | Cefor | os dois documentos |
| **O que pretos, pardos, indígenas e quilombolas apresentam no cadastro por títulos?** O texto cobra, e a tela não pede | Cefor | os dois documentos |
| Por quanto tempo guardar a inscrição que nunca foi enviada | política de dados | pendência B-2 do manual. Hoje o GPS não apaga nenhuma |
| Ligar a medição da jornada | encarregado de dados | desligada |

**Uma correção da primeira rodada.** Eu tinha escrito que pedir menos documentos pouparia a comissão. Quase nada: o Edital já manda analisar só quem foi sorteado ou classificado. O ganho é do candidato, com 12 toques e quatro buscas a menos, e de não guardar documento de quem nunca será chamado.

## Riscos para o primeiro Edital

| Risco | Como diminuir |
|---|---|
| **As reservas com documento sem lugar na tela.** Alguém pode ser indeferido por não entregar o que não tinha onde entregar | responder às duas perguntas em negrito antes de usar os modelos de ingresso com reserva e o de cadastro |
| A pessoa não sabe transformar foto em PDF | escolher um primeiro Edital sem documentos na inscrição, ou concluir o trabalho da foto |
| Arquivo quebrado descoberto depois do prazo | decidir o item 1 |
| O código de acesso demorar a chegar, ou cair no spam | testar o correio de produção com endereços de fora do Ifes |
| Um erro que só aparece em aparelho real | o teste com pessoas, antes |
| Muitas entregas entrando de uma vez | publicar na homologação, percorrer uma inscrição inteira e só então abrir o Edital |

## Encerrar, ou outra rodada?

**Encerrar.** Não recomendo uma terceira auditoria. Os achados desta rodada já foram menores que os da primeira, e os mais úteis vieram de trocar de navegador, e não de olhar de novo as mesmas telas. O próximo ganho grande vem de pessoas.

Antes do teste, nesta ordem:

1. Entrar na `main`: #872, #873 e #874, nessa ordem. O #876 entra a qualquer momento.
2. Decidir o item 1, a única peça de código que eu ainda faria antes de um Edital com documentos.
3. Três a cinco pessoas, com o próprio celular, pelo [roteiro](auditoria-excelencia-da-inscricao-2027-01-01/roteiro-de-teste-com-pessoas.md).

Os itens 2 e 3 são melhorias de conforto. Podem esperar o que as pessoas disserem.

**O que faria reabrir a frente:** alguém parar antes de enviar achando que terminou, perder algo que digitou, ou precisar de ajuda para continuar.

## As metas de tempo

São **estimativas**, e não tempo observado. Vão do toque em "Inscrever-se" até o envio, com os PDFs já prontos no aparelho.

| | Meta | Quem passa os olhos | Quem lê tudo e digita devagar |
|---|---:|---:|---:|
| Já conectada, sem documento | 2 min | 0,7 min | 2 min |
| Com cadastro, desconectada, sem documento | 2 min | 1,7 min | 4,7 min |
| Nova, sem documento | 5 min | 2,4 min | 6,5 min |
| Nova, com 2 documentos | 5 min | 2,9 min | 8,3 min |
| Nova, com 6 documentos | — | 3,9 min | 11,8 min |

- **Dois minutos com cadastro:** alcançável em inscrição simples. Quem está desconectada depende de o código chegar rápido.
- **Cinco minutos para quem é nova:** alcançável para quem tem prática. Para quem lê tudo com calma, não.
- **Interromper e voltar sem refazer:** sim, com a 275, a 279 e a 280.
- **Só pelo celular:** só se a pessoa souber fazer PDF.
- **Saber que enviou:** a tela diz, e o e-mail também. Só o teste com pessoas prova.

*Conta: modelo de teclas (0,28 s por tecla, 1,6 s por toque, 1,35 s por decisão), dobrado na coluna da direita. Leitura de 30% e de 100% das palavras, a 180 por minuto. Código em 20 e 60 segundos. Arquivo em 5 e 30 segundos.*

Estes números são da primeira rodada. Com os toques iguais e menos texto, não há motivo para terem piorado, e não os refiz.

## O que aconteceu em cada situação difícil

| Situação | Resultado |
|---|---|
| Código errado, vencido ou colado com espaços | certo, e a tela diz quantas tentativas restam |
| Voltar no dia seguinte, ou com a sessão vencida | certo: volta à inscrição, com tudo guardado |
| Recarregar "Seus dados" antes de salvar | nome, CPF e nascimento se perdem. São três campos, e ninguém precisa sair dali |
| Recarregar, editar ou trocar de aplicativo na inscrição | certo desde a 280 |
| Sem internet | a tela diz que não guardou, e guarda quando ela volta |
| Duas abas com a mesma inscrição | certo: uma não desfaz a outra nos dados do Edital. O telefone ainda pode voltar ao anterior |
| Corrigir um dado noutra aba com a revisão aberta | o envio é recusado, e a pessoa confere de novo |
| Retificação que troca o dado pedido | a resposta antiga sai, e a nova pergunta aparece em branco |
| Trocar de modalidade com arquivos | certo, e pergunta antes de descartar |
| Arquivo errado, vazio, de 11 MB, foto | recusa clara, e diz o que fazer |
| PDF cortado ou com senha | **aceito**; é o item 1 |
| Prazo que termina no meio | nada é enviado, e a tela explica |
| Dois toques em "Enviar" | uma inscrição e uma mensagem |
| "Sair", em computador compartilhado | certo: nada fica no navegador |
| Link de campanha com a vaga indicada | certo: a vaga abre no alto |
| Voltar ao comprovante meses depois | a página diz a situação de agora: renúncia, vaga confirmada, Edital cancelado |

## O que só pessoas podem responder

1. Percebem que ainda falta "Enviar inscrição" depois de revisar?
2. Entendem a reserva de vagas sem ajuda, hoje sem as explicações?
3. Conseguem transformar foto em PDF, e quanto tempo isso leva?
4. Sabem que a data de nascimento veio do cadastro, e onde corrigi-la?
5. Convertem anos em meses sem errar?
6. Depois de enviar, sabem que não foram aprovadas ainda, e o que fazer amanhã?

## O que não foi verificado

- iPhone e Android de verdade, leitor de tela e Samsung Internet. Simulador não é aparelho.
- Quantas pessoas desistem, e onde. Não há dado de produção.
- O tempo real de uma pessoa.
- PDFs do CamScanner, Adobe Scan, Samsung, WhatsApp e gov.br. Não tive arquivos.

## A revisão independente

Outro leitor examinou as entregas 280 a 282 sem ver as minhas conclusões e achou nove pontos. Todos foram corrigidos antes de você ler isto. Os mais sérios: uma aba antiga desfazia a correção feita noutra; a revisão aberta congelava um valor que não mostrava; e quem tinha renunciado à vaga lia que havia convocação aberta. Um virou decisão registrada: a data de nascimento do cadastro não sai no comprovante em papel, como a 180 já tinha decidido.

O telefone tem, desde a 275, o primeiro desses problemas. Como ele não entra na classificação, ficou registrado, e não corrigido.

## Como foi medido

Na [pasta do estudo](auditoria-excelencia-da-inscricao-2027-01-01/): `medir_jornada.py`, `percorrer_modelos.py`, `cenarios_adversos.py`, `envio_lento.py`, `servidor_descartavel.py` e `percorrer_no_firefox.mjs`, com os resultados em `medidas.json`, `modelos.json` e `cenarios.json`. `cenarios.json` traz a `main` e a versão com os quatro PRs. Cada arquivo diz como rodar. O "antes" é o commit `d435734b9` nos toques, e a `main` com as entregas 275 a 279 nas alturas.

`montar_prototipo.py` e `proposta.css` fazem o protótipo a partir das telas reais. **Não são código para aplicar.**
