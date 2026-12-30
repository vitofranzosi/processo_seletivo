# Decisões — A situação da pessoa no Apoio

## D-001 — O mesmo bloco, e não uma tradução dele

O Apoio usa a mesma leitura (`portal/situacao.py`) e o mesmo modelo de tela, tirado de `acompanhamento.html` para um arquivo próprio, com um parâmetro que troca link por texto.

**Descartado:** escrever as situações na voz de quem atende. Seria uma segunda redação, que diverge na primeira mudança do portal. Foi assim que a tela dizia "aceite" a quem tinha renunciado. O primeiro protótipo fazia isso, com um texto por situação; este não tem nenhum.

**Consequência:** o bloco fala com a pessoa ("você"). É o que se quer: quem atende pode lê-lo em voz alta, e reconhece o que a pessoa descreve.

## D-002 — Cinco naturezas e duas marcas, em vez de sete etiquetas

O usuário pediu sete situações. Todas estão aqui, com um ajuste: *prazo próximo* e *recurso disponível* não são alternativas às outras, e se somam a elas. Uma convocação vencendo amanhã é ação necessária **e** prazo próximo; quem espera a análise pode ter recurso aberto. Numa lista única, uma esconderia a outra.

| Natureza | Cor | Situações do portal |
|---|---|---|
| Ação necessária | amarelo | Rascunho que ainda pode ser enviado; convocação "Agora · com você"; falta um passo; identificação pedida |
| Em análise | azul cheio | Convocação "Agora · com a comissão"; etapa à espera da comissão ou do resultado; recurso apresentado |
| Aguardando próxima etapa | azul, só contorno | Inscrição enviada, recebida ou aceita; resultado preliminar; aguardando chamada |
| Sem pendências | verde | Vaga confirmada; regularização registrada; não classificada; inscrição não aceita |
| Encerrada | cinza | Cancelada; sem efeito; renúncia; convocação indeferida, não atendida ou com desistência; reclassificada; eliminada; Edital cancelado; rascunho que não pode mais ser enviado |

*Encerrada* fala desta inscrição, ou desta convocação, e não da pessoa. O roxo sugerido para o recurso ficou de fora: a paleta do GPS não tem roxo, e o tracejado já diz "opcional".

A tabela lê o código da situação e o passo atual que o portal já calcula ("Agora · com você"). Não interpreta regra do certame.

## D-003 — O que fica ao lado do bloco

Só o que o portal não junta num lugar só: os nomes dos documentos, o motivo da devolução, o local, o recurso, as datas. Tudo sai de leituras que existem: `possibilidades.py`, a leitura da convocação, o Cronograma e as janelas de recurso.

## D-004 — A confirmação de identidade por nível

| Informação | Proposta |
|---|---|
| Edital, datas, resultado publicado | A qualquer pessoa |
| Situação, prazos, pendências, documento devolvido e o motivo dele | Nome completo, e-mail cadastrado e CPF, ditos por quem liga. Quem atende confere e não lê nada em voz alta. Se algo não bater, não confirma nem que há inscrição |
| Lista de cotas ou de deficiência, motivo de indeferimento e o que se decidiu numa verificação | Não por telefone: a pessoa lê no portal, que é autenticado, ou recebe no e-mail cadastrado |
| E-mail perdido | A recuperação de acesso |
| Terceiros | Só informação pública |

**Por que não basta e-mail e CPF para tudo:** quem conhece a pessoa costuma saber os dois. O canal que prova identidade já existe, e é o portal.

**Mudou com o teste.** O motivo do documento devolvido estava no nível mais restrito, e o atendente deixou de dizer que o comprovante tinha mais de três meses: a pessoa levaria o papel errado de novo.

**Depende da instituição.** Até lá a tela diz que é proposta.

## D-005 — Advertência só onde há risco

| Situação | Advertência |
|---|---|
| Convocação em aberto | A vaga ainda depende do resultado da comissão |
| Vaga confirmada | Não é matrícula feita, e o GPS não sabe se ela foi concluída |
| Aguardando chamada | A posição não garante vaga |
| Aguardando resultado definitivo | O resultado ainda pode mudar, e a posição não garante vaga |
| Renúncia | Se a pessoa não a reconhecer, encaminhar no mesmo dia |
| Indeferimento da convocação | Só o Edital diz se cabe contestar |

Nas outras situações, nenhuma. O "Não afirme" em todo cartão, do primeiro protótipo, virava ruído.

## D-006 — Ler cada fato uma vez

Medido em 29/12/2026, com inscrições de vinte Editais em fases diferentes, em PostgreSQL local:

| Inscrições | Página de hoje | Hoje + situação, sem cuidado | Hoje + situação, lendo uma vez |
|---|---|---|---|
| 1 | 107 consultas | 181 | **98** |
| 5 | 220 | 435 | **226** |
| 12 | 511 | 1.091 | **512** |
| 30 | 1.034 | 2.284 | **1.014** |

A última coluna é uma prova de conceito, com dez funções guardando a resposta durante uma abertura. A página de hoje já repete leituras: em 12 inscrições, a versão vigente do Edital é lida dezenas de vezes. O tempo variou com a carga da máquina (com 12 inscrições, de 0,2 a 0,5 segundo) e acompanhou as consultas: a leitura única custou o mesmo que a página de hoje, e metade da leitura sem cuidado.

**Como ficou (30/12/2026):** o GPS já guardava a versão vigente e a suspensão durante uma leitura (`160`, `194`). A `shared/leitura_unica.py` estende essa memória a onze funções de leitura, marcadas com `uma_vez`. Fora do bloco, cada função é a de sempre; nenhum comando o abre, e a suíte recusa quem tentar. O que a página lê em lote responde também pelas leituras de uma inscrição só.

| Inscrições | Antes | Apoio, com a memória | Apoio com a situação do portal |
|---|---|---|---|
| 1 | 107 | 70 | **79** |
| 5 | 220 | 137 | **167** |
| 12 | 511 | 290 | **369** |
| 30 | 1.034 | 577 | **734** |

O "Acompanhar" do portal usa a mesma memória: em 170 inscrições da base de homologação, 6.332 consultas viraram 3.967, com o HTML idêntico nas 170.

**O que ainda se repete** e fica registrado como oportunidade: a cada resultado de etapa, três consultas para achar o prazo de recurso (o resultado, a publicação própria da etapa e a publicação das inscrições). Lê-las em lote mexe na conta do prazo, que é a mesma da interposição, e pede uma mudança só para isso.

**Descartado:** cache entre aberturas, porque mostraria situação velha durante uma ligação; carregar cada cartão ao abrir, porque a ordem e a contagem precisam da situação de todos; reescrever as leituras em lote, que chegaria a perto de 90 consultas, mas mexeria nas leituras de vários apps. Fica para quando alguém com trinta inscrições existir.


## D-007 — Sem o resumo no alto, quando a lista já o diz

O "Em resumo" foi a resposta certa quando não havia situação. Com a etiqueta e o prazo no título de cada inscrição, ele repetiria. O aviso de quem não consegue entrar fica, antes de tudo.

## D-008 — O nome da lista reservada sai trocado, e não o bloco

O usuário pediu comportamento conservador até a instituição decidir se quem atende pode ler a modalidade. O bloco do portal escreve o nome em três lugares: na posição por lista, na convocação e no passo da etapa restrita. O nome do documento e o da etapa que só existem para quem está na lista dizem a mesma coisa.

**Decisão:** o texto continua o do portal, e só esses nomes são trocados por "lista reservada", "documento da lista reservada" e "Etapa reservada" (`apoio/domain/exposicao.py`). A autorização é uma constante só, e não uma variável de ambiente, porque é decisão institucional registrada em PR, e não ajuste de instalação.

**Custo aceito:** quem atende não sabe dizer qual documento da lista falta, e orienta a pessoa a ler no portal.

**Descartado:** esconder o bloco inteiro de quem concorre por lista reservada, que tiraria o prazo e a pendência justamente dela; mostrar o nome com um clique, que registra a curiosidade e não a impede.
