# Auditoria: a inscrição está boa o bastante para o primeiro Edital?

*01/01/2027, sobre a `main` em `539494594`, com as entregas 275 e 276 juntas numa cópia descartável. [Protótipo para comparar](auditoria-excelencia-da-inscricao-2027-01-01/prototipo.html) · [Roteiro de teste com pessoas](auditoria-excelencia-da-inscricao-2027-01-01/roteiro-de-teste-com-pessoas.md)*

## A resposta

**Para um Edital que não pede documento na inscrição, sim**, com as entregas 275, 276, 278 e 279 na `main`. É o caso da chamada pública por sorteio, que só os pede a quem é convocado.

**Para um Edital que pede de seis a dez documentos, ainda não.** Ele funciona, mas é longo demais no celular. O que mais pesa não é a tela: é a quantidade de documentos pedida a todos, e a conversão de cada foto em PDF.

| Pergunta | Resposta |
|---|---|
| O que já foi resolvido? | O segundo clique em "Inscrever-se", em todos os caminhos. Arquivos e telefone perdidos. O toque a mais em "Anexar" |
| O que está pela metade? | As modalidades: o lugar da explicação existe, e nenhum modelo do GPS a traz |
| O que permanece? | A foto precisa virar PDF fora do GPS. Os dados pedidos na revisão ainda se perdem ao sair dela |
| O que ninguém tinha visto? | Os dez itens da seção seguinte |

**Nada aqui foi testado com pessoas nem em celular de verdade.** Tudo rodou no Chromium, em 375 e 1280 pixels de largura, com dados fictícios.

## O que esta auditoria achou de novo

Os itens 1 a 7 estão corrigidos em dois PRs pequenos, sem mudança no banco.

| | O que acontecia | Gravidade | Situação |
|---|---|---|---|
| 1 | A revisão aceitava **-5 meses de experiência e nascimento no ano 200**, e congelava. Esses dados desempatam | alta | 278 |
| 2 | Um número grande demais **derrubava o envio** com erro 500 | alta | 278 |
| 3 | O que se declara ali **não aparecia em lugar nenhum depois do envio** | alta | 278, na página; falta o comprovante |
| 4 | Quem recarregava a inscrição depois de a sessão acabar lia **"Recurso não encontrado"** | alta | 279 |
| 5 | **Nenhuma tela de preenchimento dizia o prazo** | alta | 279 |
| 6 | O link do e-mail de confirmação prometia o comprovante e **caía na lista de inscrições** | média | 279 |
| 7 | Na conexão lenta, "Enviar inscrição" ficava **cinco segundos sem dizer nada** | média | 279 |
| 8 | A revisão pede de novo a **data de nascimento**, que o cadastro já tem. Três dos seis modelos fazem isso | alta | decisão sua |
| 9 | O sucesso do envio é uma linha pequena, no alto de **5,5 telas** com códigos de conferência | média | protótipo |
| 10 | A página da seleção **repete os mesmos requisitos** em cada vaga: cinco vagas, 7,1 telas | média | protótipo |

## Antes e depois

Refiz a medição original no código de antes, e **os números do "antes" se confirmaram em todas as 32 combinações**. O "agora" é melhor do que o "depois" informado, porque os cartões de modalidade tiraram mais um toque.

**Toques, antes → agora**

| | 0 documentos | 1 | 2 | 6 |
|---|---:|---:|---:|---:|
| Primeiro acesso | 16 → **15** | 20 → **18** | 24 → **21** | 40 → **33** |
| Cadastro incompleto | 16 → **15** | 20 → **18** | 24 → **21** | 40 → **33** |
| Completo, desconectada | 12 → **10** | 16 → **13** | 20 → **16** | 36 → **28** |
| Completo, conectada | 7 → **6** | 11 → **9** | 15 → **12** | 31 → **24** |

Celular e computador deram o mesmo número. **Só na `main`**, sem a 275 e a 276, a única melhora é um toque a menos para quem está desconectada.

**O resto, com dois documentos, no celular**

| | Primeiro acesso | Completo, desconectada | Completo, conectada |
|---|---:|---:|---:|
| Telas | 7 → 7 | 7 → 6 | 4 → 4 |
| Campos | 7 → 7 | 3 → 3 | 1 → 1 |
| Teclas | 80 → 80 | 26 → 26 | 0 → 0 |
| Decisões | 21 → 19 | 17 → 14 | 12 → 10 |
| Confirmações | 2 → 2 | 2 → 2 | 2 → 2 |
| O mesmo pedido, duas vezes | 0 → 0 | 1 → 0 | 0 → 0 |
| Rolagem mínima, em telas | 6,3 → 5,3 | 4,9 → 3,9 | 4,9 → 3,9 |
| Esperas (código, modalidade, arquivos) | 4 → 4 | 4 → 4 | 3 → 3 |
| Trocas de aplicativo, com a volta (e-mail e arquivos) | 6 → 6 | 6 → 6 | 4 → 4 |

"Cadastro incompleto" é igual a primeiro acesso, porque o que falta é o cadastro inteiro.

### O Edital de teste é mais leve que os de verdade

Percorri a inscrição nos seis modelos do GPS, do catálogo ao acompanhamento.

| Modelo | Documentos pedidos a quem concorre à ampla, e a quem escolhe uma reserva | Dados pedidos na revisão | "Sua inscrição", em telas de celular |
|---|---|---:|---:|
| Chamada pública por sorteio | 0 | 0 | 1,8 |
| Bolsista por carta e entrevista | 2 | 3 | 2,7 |
| Ingresso por sorteio, sem reserva | 6 | 0 | 5,6 |
| Ingresso por sorteio, com reserva | 6 e 7 ou mais | 0 | 5,2 |
| Cadastro por títulos, com reserva | 7 (dois facultativos) e 8 ou mais | 2 | 6,3 |
| Ingresso por títulos, com reserva | 9 e 10 ou mais | 2 | 6,2 |

Cada documento custa três toques e uma busca no celular. No ingresso por títulos são cerca de **44 toques** no primeiro acesso, pela conta da tabela anterior.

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
- **Interromper e voltar sem refazer:** sim, com a 275 e a 279, menos os dados do Edital.
- **Só pelo celular:** só se a pessoa souber fazer PDF.
- **Saber que enviou:** a tela diz, e o e-mail também. Só o teste com pessoas prova.

*Conta: modelo de teclas (0,28 s por tecla, 1,6 s por toque, 1,35 s por decisão), dobrado na coluna da direita. Leitura de 30% e de 100% das palavras, a 180 por minuto. Código em 20 e 60 segundos. Arquivo em 5 e 30 segundos.*

## O que aconteceu em cada situação difícil

| Situação | Resultado |
|---|---|
| Código errado, vencido ou colado com espaços | certo, e a tela diz quantas tentativas restam |
| Reenviar o código | certo: desligado por um minuto, com contagem |
| Voltar no dia seguinte, pela lista | certo: tudo guardado |
| Voltar pelo endereço da inscrição, sem sessão | **errado**; corrigido na 279 |
| Recarregar "Seus dados" antes de salvar | nome, CPF e nascimento se perdem |
| Recarregar a revisão, ou tocar em "Editar" | os dados do Edital se perdem; a 278 avisa |
| Duas abas, duas vagas | certo |
| Trocar de modalidade com arquivos | certo, e pergunta antes de descartar (275) |
| Arquivo errado, vazio, de 11 MB, foto | recusa clara, e diz o que fazer |
| PDF cortado no meio | **aceito**: o GPS confere só o começo do arquivo |
| Prazo que termina no meio | nada é enviado, e a tela explica |
| Dois toques em "Enviar" | uma inscrição e uma mensagem; a 279 mostra que está enviando |
| Sessão que acaba e a pessoa toca em "Enviar" | nada é enviado; com a 279, volta à revisão |
| "Sair" e voltar, em computador compartilhado | certo: nada da pessoa aparece |
| Link de campanha com a vaga indicada | certo: a vaga abre no alto, com o botão à vista |
| Só teclado, do início ao primeiro documento | certo, com foco visível |
| Teclado virtual aberto (simulado) | código e botão cabem juntos |
| Página a 320 pixels de largura | certo |
| Página a 188 pixels (celular com zoom de 200%) | sobra de lado |
| 3G ruim simulado | 4 segundos na página da seleção; de 1 a 4 nas outras |

Os indicadores da jornada não mudam: nenhuma das duas correções toca a coleta, que continua desligada em produção.

## O que eu faria, em ordem

### 1. Pedir na inscrição só o que decide a inscrição

- **Problema:** os modelos de sorteio pedem a todos CPF, quitação eleitoral, certidão e requerimento de matrícula. Só servem a quem for sorteado.
- **Evidência:** quatro dos seis documentos do ingresso por sorteio sem reserva. A chamada pública já os pede só na convocação, e o GPS já sabe fazer isso.
- **Quem e quanto:** todos os candidatos desses Editais. **Gravidade alta.**
- **Ganho:** 12 toques e quatro buscas a menos por pessoa. A comissão deixa de conferir documento de quem não foi sorteado.
- **Complexidade:** baixa no sistema, porque é conteúdo do modelo.
- **Risco:** a norma pode exigir o documento já na inscrição.
- **Decisão:** do Cefor, com você.

### 2. Aceitar a foto do documento

- **Problema:** o celular produz foto, e o GPS pede PDF.
- **Evidência:** a [auditoria anterior](auditoria-simplificacao-da-inscricao-2027-01-01.md) contou cerca de dez toques por documento para converter.
- **Quem e quanto:** quem usa celular. Hipótese: a maioria. **Gravidade alta.**
- **Dependência:** é o trabalho da sessão de digitalização. Aqui só registro que, com seis documentos ou mais, ele é condição.

### 3. Guardar os dados do Edital e pedi-los em "Sua inscrição"

- **Problema:** são campos a preencher escondidos no fim da revisão, e se perdem ao sair.
- **Evidência:** reproduzida: recarregar e "Editar" apagam os dois campos.
- **Quem e quanto:** quem se inscreve em três dos seis modelos. **Gravidade alta.**
- **Solução:** pedir junto dos outros dados, guardar no rascunho ao sair do campo, e só conferir na revisão. O congelamento no envio não muda. Se uma Retificação trocar os dados pedidos, só os que continuam iguais ficam.
- **Complexidade:** média, com um campo novo no banco.
- **Risco:** guardar dado pessoal de quem não enviou. O rascunho já guarda telefone e documentos, e o prazo de guarda seria o mesmo.
- **Decisão:** sua.

### 4. Ligar a data de nascimento ao cadastro

- **Problema:** a pessoa digita a mesma data duas vezes, e as duas podem ser diferentes. Testei: cadastro em 2000, declaração em 1950, e o GPS aceitou sem avisar. A mais velha vence o desempate.
- **Por que é decisão:** em 17/11 você decidiu não preenchê-la sozinha (spec 180, D-003), para não mudar o desempate sem o Edital dizer.
- **O que mudou:** agora se sabe que a repetição permite a divergência.
- **Opções:** usar a do cadastro, com o Edital declarando que o dado é esse; ou continuar a pedir, e recusar quando for diferente.
- **Recomendo a primeira.** Complexidade média.

### 5. Uma tela de conclusão que diz "sua inscrição foi enviada"

- **Problema:** depois do envio a pessoa cai num documento, com códigos de 64 letras por arquivo. O botão do PDF fica quatro telas abaixo.
- **Ganho:** de 5,5 para 1,6 telas. A prova continua inteira, a um toque, e no PDF.
- **Quem e quanto:** todos. **Gravidade média**, porque a informação certa já está lá.
- **Complexidade:** baixa. **Risco:** quem imprime a página em vez do PDF.
- **Decisão:** sua, sobre o [protótipo](auditoria-excelencia-da-inscricao-2027-01-01/prototipo.html).

### 6. As explicações das reservas nos modelos

- **Problema:** hoje só a ampla traz explicação. As reservas, que são as que precisam, mostram só o nome.
- **Solução:** os quatro textos já estão propostos no estado da 276. **Falta a instituição aprovar.**
- **Gravidade média, complexidade baixa.** A DP-14 não muda. Não vi, aqui, motivo novo para retomar as perguntas.

### 7. Dizer uma vez o que vale para todas as vagas

- **Ganho:** de 7,1 para 4,9 telas, com cinco vagas. Com sete, a página tem hoje 9,4.
- **Limite:** o primeiro botão não sobe. Desce um pouco no computador.
- **Gravidade média, complexidade média.** Só quando as vagas forem mesmo iguais.

### 8. Ajustes menores

| Ajuste | Por quê |
|---|---|
| Levar os dados do Edital ao comprovante e ao e-mail | é o que a pessoa guarda; muda um documento, por isso ficou fora da 278 |
| Lista de documentos e revisão mais enxutas | de 6,2 para 5,2 telas, e de 4,3 para 3,3; "Somente PDF, até 10 MB" aparece dez vezes |
| Recusar PDF que não abre | hoje a comissão descobre depois |
| "Se este endereço puder ser utilizado…", na tela do código | protege a privacidade e confunde; cabe frase mais simples |

## O que eu não mexeria

- **As duas declarações, a revisão e o toque final.** É onde se percebe o erro.
- **O código por e-mail.** Custa uma troca de aplicativo e dispensa senha.
- **Guardar "Seus dados" no meio da digitação.** São três campos numa tela da qual ninguém precisa sair.
- **A ordem das telas.** Não vi passo que possa sumir.

## Antes do primeiro Edital

1. Entrar na `main`: 275, 276, 278 e 279.
2. Ver três a cinco pessoas usando o próprio celular, pelo [roteiro](auditoria-excelencia-da-inscricao-2027-01-01/roteiro-de-teste-com-pessoas.md).
3. Se o Edital pedir documentos: rever quais (item 1) e resolver a foto (item 2).
4. Se ele pedir dados na revisão: decidir os itens 3 e 4.

## O que não foi verificado

- Celular de verdade, leitor de tela, Safari e Firefox. O teclado virtual foi simulado diminuindo a janela.
- Quantas pessoas desistem, e onde. Não há dado de produção, e nenhum número daqui é taxa de desistência.
- O tempo real de uma pessoa.
- Retificação publicada no meio do preenchimento, além do que a suíte já cobre.

## A revisão independente

Outro leitor, sem ver as minhas conclusões, conferiu as duas correções. Na 278 não achou defeito que impedisse a entrega. Na 279 achou seis pontos, e todos foram corrigidos antes de você ler isto. Os principais: a tela dizia "envie até" a quem já tinha atingido o limite, e a dica sobre o e-mail aparecia a quem tinha entrado certo. Os achados sobre a jornada, desta página, são meus e saíram dos roteiros abaixo, que qualquer um pode repetir.

## Como foi medido

Na [pasta do estudo](auditoria-excelencia-da-inscricao-2027-01-01/): `medir_jornada.py` (32 inscrições em cada uma das três versões), `percorrer_modelos.py` (seis modelos, duas larguras), `cenarios_adversos.py` e `envio_lento.py`, com os resultados em `medidas.json`, `modelos.json` e `cenarios.json`. Cada arquivo diz como rodar. O "antes" é o commit `d435734b9`.

`proposta.patch` é o rascunho do protótipo. **Não é código para aplicar**: os dados do Edital ali são de mentira, e faltam testes. Uma diferença de método: a 276 volta ao ponto da página por uma âncora, que o navegador conta como navegação. Nos resultados crus ela soma uma tela, e a tabela a desconta.
