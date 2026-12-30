# Auditoria: o Requerimento de Matrícula pedido duas vezes, no formulário e em arquivo

30/12/2026, sobre a `main` em `a5644cf9`. Só diagnóstico: nenhuma linha do produto mudou, e nenhuma spec foi aberta.
A reprodução usou um banco de teste descartável e pessoas fictícias.

## 1. Conclusão

**Para o aceite em lote (spec 251): não há impedimento de integridade.** O aceite trava a versão do formulário, e a trilha grava qual foi. Ver a seção 6.

**Os dois são o mesmo documento.** O Anexo II dos Editais e o formulário do GPS têm o mesmo destinatário (o Registro Acadêmico), o mesmo pedido e a
mesma declaração de veracidade. Pedir os dois não acrescenta garantia, e cria três problemas: a pessoa responde duas vezes; quem preencheu só o
formulário fica devendo o arquivo, e não pode ser aceito; e os dois podem divergir.

**Recomendação: um aviso na Revisão do Edital, antes de publicar, quando os dois são pedidos.** Sem bloqueio, sem migration e sem campo novo. Não criar
conferência do formulário nem sincronia entre os dois.

**O que depende do Cefor** é decidir se o formulário substitui o arquivo. Nada do que li na norma ou nos Editais exige o papel, mas quem confirma é o
Registro Acadêmico (seção 9).

## 2. O que foi confirmado

| # | Achado | Onde |
|---|---|---|
| C-1 | **Três dos seis modelos do GPS trazem o Requerimento como arquivo obrigatório, na inscrição**: os dois de sorteio para ingresso e o de títulos. O formulário vem desligado em todos | `editais/referencia/modelos/` |
| C-2 | **Só um dos três avisa disso.** A limitação está escrita no sorteio sem reserva; nos outros dois, não | `editais/referencia/catalogo.py` |
| C-3 | **Quem parte do modelo e liga o formulário fica com os dois, e a publicação nada diz.** Um Edital com os dois foi publicado, e nenhum dos avisos da conferência cita o Requerimento | reprodução |
| C-4 | **O GPS já explica, mas num lugar escondido.** *"Se você mantiver os dois, o candidato fará a mesma coisa duas vezes"* está numa ajuda recolhida, no fim da etapa Inscrição, longe dos Documentos exigidos | `compor_inscricao.html` |
| C-5 | **Depois de publicado, não há como retirar o arquivo pela tela.** A Retificação só o torna facultativo, e isso vale para as próximas chamadas, não para as já feitas. O momento do formulário não se retifica | `interface/retificacao.py`; D-014 da `115` |
| C-6 | **O formulário muda depois de o arquivo ter sido conferido, e o arquivo não.** Ver a seção 4 | reprodução |
| C-7 | **O arquivo leva ao setor o que a `221` tirou de propósito**: cor ou raça, renda e necessidade específica. E pede oito dados que a `029` recusou por falta de finalidade | campos do Anexo II |

A `029` já previa isto como risco R-3, *"o PDF que nunca sai"*: cada Edital decide retirar o papel, e o perigo era nenhum decidir. A solução escolhida foi
o texto de ajuda. Ele não bastou.

### Hipóteses

- **H-1. O Edital do relato caiu neste caminho.** Provável, por ter as duas colunas. Não o abri.
- **H-2. Já houve divergência de verdade.** O GPS permite; não sei se aconteceu.
- **H-3. A comissão usa o arquivo para conferir algo além do preenchimento**, como comparar o RG. Pergunta 2 da seção 9.

## 3. O que cada caminho cobre

Li o Anexo II de seis Editais do Cefor (28, 35, 57, 59, 77 e 78/2026). São os mesmos campos em todos.

| | Arquivo (Anexo II) | Formulário do GPS |
|---|---|---|
| Nome, CPF, curso | a pessoa redigita | vêm da inscrição |
| E-mail | digitado, sem prova | o da conta, já provado |
| Nascimento, filiação, sexo, cor ou raça, estado civil, endereço, celular, necessidade específica | sim | sim |
| RG | sim | facultativo desde a `242` |
| Renda | soma da família | faixa por pessoa, que é o que a Plataforma Nilo Peçanha pede |
| Nacionalidade e título de eleitor | não | sim |
| Foto, tipo sanguíneo, filhos, profissão, se trabalha, com quem mora, quantos moram, telefone fixo | sim | não, por decisão da `029` |
| Preenchimento incompleto | a comissão descobre depois | não se envia |
| Declaração de veracidade | caixa marcada no PDF | aceite com data, conta e o texto exato que a pessoa leu |
| Assinatura | não há linha para ela | não há; a do responsável é documento à parte |
| Conferência pela comissão | sim | não |
| Correção | só se a comissão o devolver | pela pessoa, no prazo, guardando a versão anterior |
| Chega à planilha de matrículas | não, alguém transcreve | sim |
| Chega ao setor | se a presidência o incluir | se a presidência o incluir, sem os três dados sensíveis |

## 4. A divergência, reproduzida

Lia enviou o arquivo e o formulário. A comissão marcou o arquivo como conforme. Com o prazo aberto, Lia mudou de endereço.

| Passo | Resultado |
|---|---|
| Atualizar o formulário | **aceito** |
| Enviar o arquivo corrigido | **recusado**: *"já foi conferido pela comissão, e não recebe outro arquivo"* |
| Situação para a comissão | continua pronta para o aceite, com o arquivo conforme |
| Aceite | registrado; a trilha cita a versão **nova** do formulário |
| Atualizar depois do aceite | recusado |

| O que sai | Versão que leva |
|---|---|
| Planilha de matrículas | **nova** |
| Pacote e página do setor, o arquivo | **antiga**, marcada como conferida |
| Pacote e página do setor, o formulário | **nova**, marcada como *"declarado pela pessoa; sem conferência"* |

Se a presidência incluir os dois, **o setor recebe dois Requerimentos diferentes, e o que traz o selo de conferido é o desatualizado**. Com o arquivo
pedido na inscrição dá no mesmo, com meses de distância; só que ali ele sai como *"enviado na inscrição; sem conferência na convocação"*.

**Menor de 18 anos não tem este problema.** O papel assinado pelo responsável (`242`) sai do próprio formulário: ao atualizar, a assinatura deixa de
valer e o aceite é recusado até chegar outra. Também foi reproduzido. Esse documento não é duplicata, e nenhum aviso deve tratá-lo como tal.

## 5. O formulário pode substituir o arquivo?

**Pelo que os Editais pedem, sim.** Sete deles (28, 35, 57, 58, 59, 77 e 78) exigem o Anexo *preenchido e com o termo marcado*, e não assinado. O 76 diz
que *"não é necessário a assinatura"*. No 69, preenche-se no balcão.

**Pelas normas lidas na `242`, nada exige papel.** O regulamento da graduação pede que o responsável requeira pelo menor, e isso a `242` já atende. Para
técnico, pós e FIC, quem decide é o Edital.

| Falta resposta de | Sobre |
|---|---|
| Registro Acadêmico | se matricula só com o formulário; se usa algum dos oito dados que ele não pede; se precisa dos três dados sensíveis (P-1 da `221`) |
| Procuradoria | se o aceite pela conta, provada por código no e-mail, basta como assinatura eletrônica (Lei 14.063). O ato do Ifes que fixa o nível não foi procurado |
| Encarregado de dados (LGPD) | se o arquivo com cor, renda e saúde pode continuar indo ao setor |

**Retirar o arquivo também pede rever o texto do Edital**: a lista de documentos e frases como *"e-mail informado no Anexo II"*.

### O formulário precisa de conferência?

**Não.** Ele não aceita campo obrigatório vazio, confere listas, datas e o CPF do responsável, e tira município e estado do CEP. O resto é declaração, e a
pessoa responde por ela. Comparar com os documentos cabe ao Registro Acadêmico, na matrícula. Se a pergunta 2 da seção 9 mostrar que a comissão confere
mais do que o preenchimento, este ponto se reabre.

Hoje o leem: o Gestor, na página da inscrição; o setor, se a presidência incluiu; e quem exporta a planilha. **Na página em que se conferem os documentos
aparece só que foi enviado e quando**, e não o conteúdo.

## 6. O aceite em lote

Não há impedimento, por três motivos conferidos no código e na reprodução:

1. O formulário enviado não muda; a correção cria outra versão, e a anterior fica.
2. O aceite e a atualização disputam a mesma trava: um termina antes do outro. Depois do aceite, a atualização é recusada.
3. A trilha do aceite cita a versão do formulário, pessoa a pessoa.

**Um cuidado para a 251:** travar as inscrições antes de ler as respostas, como o não atendimento em lote já faz. O comando que registra o desfecho só
trava sozinho quando ninguém lhe entrega a leitura pronta; o risco seria um **documento** chegando no meio, e não o formulário.

O lote também não piora a divergência: ela existe igual no aceite individual.

## 7. Alternativas

| | O que é | Avaliação |
|---|---|---|
| A | Não mudar nada além dos rótulos da `251` | Aceitável. A comissão deixa de confundir as colunas, mas o próximo Edital repete o erro, e depois de publicado não há volta |
| **B** | **Aviso na Revisão e na etapa Inscrição, e a limitação escrita nos outros dois modelos** | **Recomendada.** O menor acréscimo que age na hora certa |
| C | Impedir a publicação | Contraria a FR-395 da `029` (o Edital decide) e erra quando o arquivo é mesmo outro papel |
| D | Trocar os modelos: formulário ligado, sem o arquivo | É o destino certo, e cabe depois da resposta do Cefor. São três versões novas, com revisão de domínio |

### Como a B funciona

Quando o Edital liga o formulário e tem um Documento Exigido com *"Requerimento de Matrícula"* no nome, a conferência acrescenta um aviso:

> Este Edital pede o Requerimento de Matrícula pelo GPS e também em arquivo («Requerimento de Matrícula – Anexo II»). A pessoa responderia a mesma coisa
> duas vezes, e os dois podem divergir. Se o arquivo não for outro papel, retire-o em Documentos exigidos.

É mais uma regra ao lado das que já existem em `editais/domain/validation.py`, e aparece sozinha nas duas telas. Fica de fora o requerimento assinado pelo
responsável, reconhecido pela finalidade. Testada a busca pelo nome nos seis modelos: acha os três certos e não confunde a *"Ficha de Inscrição –
Requerimento de Inscrição"*. **O limite:** um documento chamado só de "Anexo II" escapa. É aceitável num aviso.

### Para Editais já publicados com os dois, sem código

- **Na formalização, a presidência inclui só o formulário do GPS**, e não o arquivo. Isso já evita entregar versões diferentes ao setor.
- Se houver novas chamadas, uma Retificação pode tornar o arquivo facultativo.

## 8. O que não vale construir

- **Conferência do formulário pela comissão**: trabalho novo por pessoa, sem ninguém que o tenha pedido.
- **Reabrir a conferência do arquivo quando o formulário muda, ou comparar os dois**: mantém viva a duplicidade que se quer acabar.
- **Impedir a atualização depois da conferência**: a pessoa deixaria de corrigir o endereço por causa de um papel repetido.
- **Um tipo novo de documento, "Requerimento em arquivo"**: campo publicado e regra de Retificação para detectar o que o nome já diz.
- **Gerar o Anexo II em PDF a partir do formulário**: o setor já recebe um PDF do GPS.
- **Retirar o documento pela Retificação**: mexe com inscrição já enviada, e o aviso evita a necessidade.

### Convivência com a `243` e a `246`

**Nada a ajustar.** A `243` (nome social) põe os dois nomes no PDF do formulário, e não alcança o arquivo que a pessoa preenche: mais uma razão para ficar
só com o formulário. Ela não toca na conferência do Edital, onde o aviso entraria. A `246` mudou como se responde, e não o que se pergunta nem o que sai.

## 9. Decisões e perguntas

### Suas

- **D-1. Fazer a B, num PR pequeno, depois da `251`?** Recomendo **sim**. Não depende de resposta de ninguém: só avisa.
  **Decidido em 30/12: sim**, e feito como FR-395a da `029`. Saiu antes da `251`, porque os arquivos são outros.
- **D-2. Trocar os três modelos (a D)?** Recomendo **esperar o Cefor**. Se ele confirmar, sim.

### Para o Cefor

1. *Se a pessoa preencher o Requerimento de Matrícula no sistema e aceitar a declaração, vocês ainda precisam do Anexo II em arquivo? Para quê?*
2. *Ao conferir o Anexo II, a comissão olha algo além de estar preenchido e com o termo marcado?*
3. *O Registro Acadêmico usa foto, tipo sanguíneo, número de filhos, profissão, se trabalha, com quem mora, quantos moram na casa ou telefone fixo?*
4. *Se a pessoa mudar de endereço depois de enviar, qual vale para a matrícula: o do Anexo ou o atualizado no sistema?*
5. *O Requerimento deve ser pedido a todos na inscrição, como hoje, ou só a quem for convocado?*
6. *No Edital em que aparecem as duas colunas, o arquivo é outro papel ou o mesmo Requerimento?*

## 10. O que não foi verificado

O Edital do relato e o banco de homologação; as telas do portal com os dois pedidos; o aviso proposto, que só foi ensaiado na busca pelo nome; e o ato do
Ifes sobre assinatura eletrônica. O texto das normas é o já lido no `research.md` da `242`, e não foi relido.
