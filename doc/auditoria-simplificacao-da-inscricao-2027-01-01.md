# Auditoria: o que ainda complica a inscrição no GPS

*01/01/2027. Auditoria e proposta: nada do portal mudou. [Protótipo navegável](auditoria-simplificacao-da-inscricao-2027-01-01/prototipo.html), para celular e computador.*

## A resposta

**O maior problema que sobrou não é a quantidade de toques. É o trabalho que se perde sem aviso.** Percorri a inscrição num navegador de verdade e achei quatro perdas, todas no caminho de quem usa o celular. Os toques a mais também existem, e saem junto.

| | O que acontece hoje | Comprovado |
|---|---|---|
| 1 | **Foto é recusada.** O campo só aceita PDF, e o celular produz foto. A pessoa sai do GPS para converter | sim |
| 2 | **Escolher dois arquivos e anexar um apaga o outro**, sem aviso | sim |
| 3 | **Escolher o arquivo e tocar em "Revisar"** vai para a revisão sem anexar nada. Lá diz que falta | sim |
| 4 | **O telefone digitado some** se a página recarrega, ainda que um documento tenha sido anexado depois. A tela promete: "Seus dados e arquivos ficam guardados" | sim |
| 5 | **Quem tem cadastro e está desconectado** clica duas vezes em "Inscrever-se" | sim |
| 6 | **Cada documento pede um toque a mais**, em "Anexar" | sim |
| 7 | **Quem usa teclado ou leitor de tela perde o lugar** na página depois de cada documento | sim |

O celular descarta páginas em segundo plano com frequência, sobretudo quando a pessoa vai à câmera ou aos arquivos. Por isso a perda 4 é mais comum do que parece. Quantas vezes, só a medição dirá.

## Quanto cada pessoa faz hoje

Mesmo Edital, mesmas exigências, mudando só os documentos. Os números são **toques, hoje → com a proposta**:

| | 0 documentos | 1 | 2 | 6 |
|---|---:|---:|---:|---:|
| Primeiro acesso | 16 → 16 | 20 → 19 | 24 → 22 | 40 → 34 |
| Cadastro incompleto | 16 → 16 | 20 → 19 | 24 → 22 | 40 → 34 |
| **Cadastro completo, desconectada** | 12 → **11** | 16 → **14** | 20 → **17** | 36 → **29** |
| Cadastro completo, conectada | 7 → 7 | 11 → 10 | 15 → 13 | 31 → 25 |

Com dois documentos:

| | Telas | Campos | Teclas | Trabalho mínimo |
|---|---:|---:|---:|---:|
| Primeiro acesso | 7 → 7 | 7 | 80 | 89 s → 83 s |
| Cadastro incompleto | 7 → 7 | 7 | 80 | 89 s → 83 s |
| Cadastro completo, desconectada | 7 → 6 | 3 | 26 | 62 s → 53 s |
| Cadastro completo, conectada | 4 → 4 | 1 | 0 | 40 s → 34 s |

- **O cadastro único vale muito:** com dois documentos, são 24 toques e 80 teclas de quem é novo, contra 15 toques e nenhuma tecla de quem já está conectado.
- **Celular e computador pedem o mesmo.** O que muda é a altura: no celular, a tela da inscrição tem 2,6 telas e 190 palavras.
- **Cadastro incompleto é igual a primeiro acesso**, porque o que falta é o cadastro inteiro.
- O trabalho mínimo é de quem conhece a tela, não erra e não lê, e não inclui esperar o código. Os segundos ganhos são poucos. **O ganho maior é não perder trabalho nem repetir pedido**, e isso esta conta não mede.
- Cada arquivo conta três toques para escolher (abrir, entrar nos arquivos, tocar nele). Varia de aparelho para aparelho.

## As propostas

### 1. "Confirmar código e continuar a inscrição"

O botão do código passa a dizer o que faz, e faz. Acima dele: "Ao continuar, você abre sua inscrição em *Professor de Informática*. Ela ainda não será enviada." Quem tem cadastro vai direto ao formulário, e quem não tem, a "Seus dados".

**A proteção continua, porque ela sempre foi o gesto, e não o lugar dele.** Montei um rascunho e conferi:

| Situação | Resultado |
|---|---|
| Endereço compartilhado | leva até a tela, com a vaga nomeada, e não passa dali sem o código e o toque |
| Código errado | nada se abre |
| Vaga trocada à mão, de fora ou inexistente | nada se abre |
| Duas abas, duas vagas | cada botão abre a vaga que a tela dele nomeia |
| Quem tem e quem não tem conta | veem a mesma tela: ela não conta quem é candidato |
| Formulário vindo de outro site | recusado |

**Falta resolver na entrega:** quem chega pela junção de contas, quem já enviou inscrição naquela vaga e quem atingiu o limite. O botão não pode prometer o que não cumpre, e antes do código o GPS não pode dizer que sabe quem é.

**Isto muda uma decisão da [269](../specs/269-dados-que-abrem-a-inscricao/spec.md)**, que deixou esse caso de fora à espera da medição. Hoje um teste garante o segundo clique.

### 2. Escolher o arquivo já anexa

Resolve os itens 2, 3, 6 e 7 de uma vez. O nome do arquivo, a barra de progresso, a recusa com motivo e "Substituir ou remover" continuam. Enquanto um arquivo sobe, os outros campos esperam. Depois, o foco vai para o próximo documento que falta. Sem JavaScript, o botão "Anexar" continua lá.

Cuidado que o rascunho mostrou: a resposta do servidor troca o bloco inteiro de documentos, e ligar o campo duas vezes anexaria em dobro. Precisa de teste próprio, com conexão lenta.

### 3. Guardar o telefone quando a pessoa sai do campo

Resolve o item 4 e torna verdadeira a promessa da tela. Até lá, a frase não deveria estar ali.

### 4. Aceitar foto

É a mudança de maior efeito no celular, e a mais cara. Hoje a tela ensina a converter: compartilhar, imprimir, compartilhar de novo, salvar em arquivos, voltar ao GPS e escolher. Isso **por documento**. Com a proposta, a pessoa fotografa e o GPS monta o PDF.

**Precisa de decisão sua, e de spec própria:** a regra "somente PDF" é da `009` (FR-045). É preciso decidir legibilidade, várias páginas num arquivo, tamanho e o que a comissão recebe. Não medi o tempo que a conversão toma.

## O que eu não mexeria

| Passo | Por quê |
|---|---|
| A revisão antes do envio | é onde se percebe o erro, e depois não há como corrigir |
| As duas declarações | são atos diferentes, e a pessoa responde por elas |
| "Enviar inscrição" como toque próprio | é a decisão |
| O código por e-mail | é o que dispensa senha |
| Entrar sozinho quando o sexto dígito é digitado | economizaria um toque, e tiraria o gesto que autoriza abrir a inscrição |
| Escolha da modalidade | está no estudo da inscrição guiada, em andamento noutra frente |

**Redigitação:** nome, CPF, nascimento e e-mail não se repetem, e o telefone vem da última inscrição enviada. Não achei dado já conhecido sendo pedido de novo neste Edital.

**Mensagens repetidas:** a tela da inscrição diz no alto e de novo no bloco de documentos quantos já foram anexados. É ajuste de texto, para a mesma entrega.

**Reaproveitar documentos de outra inscrição:** estudo separado. Documento vence, e cada Edital pede o seu.

## O que recomendo

1. **Uma entrega pequena, já:** as propostas 1, 2 e 3 juntas. São as mesmas telas, sem mudança no banco.
2. **Um estudo curto sobre foto**, antes do primeiro Edital em produção.
3. **Ver três a cinco pessoas** usando o celular delas, antes e depois. Nenhum número acima substitui isso.

## Depois das entregas 1 e 2 (01/01/2027)

Repeti as medidas com as duas entregas juntas (`274` e `275`, ainda sem merge): os mesmos quatro perfis, o mesmo Edital, no celular e no computador. **O resultado real ficou igual ao da proposta**, em todas as combinações.

| Toques, antes → depois | 0 documentos | 1 | 2 | 6 |
|---|---:|---:|---:|---:|
| Primeiro acesso | 16 → 16 | 20 → 19 | 24 → 22 | 40 → 34 |
| Cadastro incompleto | 16 → 16 | 20 → 19 | 24 → 22 | 40 → 34 |
| **Cadastro completo, desconectada** | 12 → 11 | 16 → 14 | 20 → **17** | 36 → **29** |
| Cadastro completo, conectada | 7 → 7 | 11 → 10 | 15 → 13 | 31 → 25 |

| Trabalho perdido | Antes | Depois |
|---|---|---|
| Telefone digitado, e a página recarrega | some | continua lá |
| Dois arquivos escolhidos em seguida | um some | os dois anexados |
| Escolher e tocar em "Revisar" | nada anexado | os dois anexados |
| Lugar na página depois de anexar, pelo teclado | começo da página | o documento |
| Pedir a mesma inscrição duas vezes | quem tem cadastro e está desconectado | ninguém |

**Continua em aberto:** a foto no lugar de PDF, e os dados que alguns Editais pedem na revisão, que ainda se perdem numa recarga. Nenhuma pessoa de fora testou.

## A sequência, depois da decisão de 01/01/2027

O usuário decidiu priorizar os problemas daqui antes da escolha da modalidade, e deixar a inscrição guiada por perguntas para o futuro (estudo no PR 855). Uma entrega por PR, na ordem:

| | Entrega | O que resolve | Depende de decisão? |
|---|---|---|---|
| 1 | **O código já continua a inscrição** | o segundo clique | não |
| 2 | **Escolher o arquivo já anexa, e o telefone se guarda** | arquivos e telefone perdidos, o toque a mais, o foco | não |
| 3 | **Modalidade em cartões, com explicação** | a lista de nomes sem explicação | uma, pequena: se a explicação sai no PDF |
| 4 | **Aceitar foto** | a conversão para PDF no celular | **sim**: muda a regra "somente PDF" da `009` |

**Entregas 1 e 2:** nenhuma muda o banco nem acrescenta etapa. Cada uma repete as medidas desta auditoria depois de pronta.

**Entrega 3, sem mudar o banco nem a DP-14:**
- O campo de descrição da modalidade já existe. Na composição ele viaja oculto; na Retificação já se edita. Falta mostrá-lo na composição e no portal.
- Cartões de escolha única, como os que os grupos de prioridade já usam. Onde a ampla vem marcada hoje, continua marcada.
- A frase "quem escolhe uma reserva também concorre à ampla" só aparece quando a vaga tem ampla concorrência.
- A revisão diz a modalidade escolhida e a consequência dela.
- Descrição vazia: o cartão mostra só o nome, e a composição avisa o gestor, sem impedir.
- **Cuidado:** hoje trocar a modalidade recarrega a página. Em cartões, quem usa o teclado passaria por uma recarga a cada seta. A escolha precisa ser guardada sem recarregar.
- Os três modelos do GPS com reserva precisam de texto revisado por quem conhece a regra.

**Registrado à parte, sem prazo:** deixar de marcar a ampla (DP-14). O risco existe com qualquer número de modalidades, e resolvê-lo por inteiro pede um campo novo no banco.

## Como foi medido

Os roteiros estão na [pasta da auditoria](auditoria-simplificacao-da-inscricao-2027-01-01/): `medir_jornada.py` (32 inscrições em cada variante), `perdas.py`, `seguranca_da_proposta.py` e `proposta.patch`, o rascunho usado para medir o "depois". O rascunho **não foi aplicado**. Com ele, 374 testes atuais que passam por essas telas continuaram verdes, e cinco jornadas de navegador falharam, todas à procura do botão "Entrar", que mudou de nome.
