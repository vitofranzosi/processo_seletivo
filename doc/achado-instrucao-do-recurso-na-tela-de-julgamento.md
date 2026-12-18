# Achado: a instrução do recurso só se faz na tela de quem julga

*18/12/2026. Registro, e não escopo: a evolução espera decisão do usuário.*

## O que acontece

A instrução do recurso é de quem conduz a seleção: quem gere a comissão ou preside o Processo
(036). É ela que leva ao julgamento a prova que já está na inscrição, como o parecer atacado ou um
documento. O domínio aceita a instrução dessa pessoa. A interface não oferece um caminho para ela.

- **Onde fica a instrução:** o único lugar é a tela da peça (`interface:recurso`), e a lista de
  recursos (`interface:recursos`) é o caminho até ela.
- **Quem abre essas telas:** as duas exigem, na entrada, a permissão de julgar
  (`require_permission(ator, recursos_admitir.PERMISSAO)`, em `_peca_para_julgar` e em
  `recursos_do_edital`, `interface/views.py`).
- **O bloco da instrução:** fica dentro da peça, e só aparece a quem tem a base da gestão da
  comissão.

Na prática, só instrui pela interface quem acumula os dois papéis: conduzir e julgar. A Visão do
Sistema já registrava a limitação, em *Instrução: como a prova chega a quem julga*.

## Por que isso importa agora

A spec 196 (FR-9819) pôs a instrução em Minhas atividades e no Centro, como ação de quem conduz.

- **Até o #643:** a linha levava à tela que recusa quem só conduz.
- **Desde o #643:** para quem conduz sem o papel de julgar, a linha é *Impedida* e sem link.
  - Ela diz *"Hoje a instrução fica na tela de julgamento do recurso, que só abre para quem julga
    recursos"*.
  - Sobre quem resolve, ela diz que o GPS não identifica, porque hoje ninguém resolve pela interface.

## O que não é a saída

**Conceder o papel de Julgador a quem preside, só para abrir a tela.** O Julgador de recursos fica
fora da cadeia de quem avaliou e divulgou. Acumular os dois papéis para alcançar a instrução desfaz a
separação de funções. Além disso, o papel vale para os recursos de toda a unidade, e não só deste
Processo. Por decisão do usuário de 18/12, a linha impedida **não** recomenda essa concessão.

## A evolução necessária

Permitir a instrução a quem tem essa responsabilidade, a gestão da comissão ou a presidência,
**sem** lhe dar o que é de quem julga. Os pontos a decidir:

- **O que quem instrui precisa ver:** a peça, para escolher o que anexar, o que inclui a
  fundamentação e o protocolo de quem recorreu, que são dados pessoais. Hoje só quem julga lê
  isso pela interface.
- **O que não pode alcançar:** a admissibilidade e a decisão, que continuam só de quem julga, com
  os impedimentos de hoje.
- **Onde fica a tela:** uma tela própria de instrução, que mostre só o necessário para instruir, ou
  a peça aberta a quem instrui com o bloco de decisão oculto. A tela própria separa melhor as
  funções; a peça aberta reaproveita mais.
- **A trilha:** a instrução já registra espécie e escopo, e nunca conteúdo. A leitura da peça por
  quem instrui também precisaria entrar na trilha.

Até lá, a linha impedida fica como está, e quem conduz e também julga continua instruindo pela peça.

## Onde mora

- **A derivação:** `interface/andamento.py`, em `_providencias_da_instrucao` e
  `RAZAO_DA_INSTRUCAO_SEM_JULGAR`.
- **As telas:** `interface/views.py`, em `_peca_para_julgar`, `recursos_do_edital` e
  `_instrucao_da_peca`.
- **Os testes:** `tests/interface/test_minhas_atividades_papeis.py`
  (`test_instruir_o_recurso_e_de_quem_conduz_e_decidir_e_do_julgador`) e
  `tests/integration/treinamento/test_centro_nos_cenarios.py` (C08).

## Desfecho (18/12/2026)

O usuário escolheu a tela própria e pediu a spec. A [spec 197](../specs/197-tela-de-instrucao-do-recurso/spec.md) a especificou (#646), e a implementação a entregou:

- **As telas:** a tela de instrução de um recurso e a lista dos recursos a instruir, em `interface/instrucao_do_recurso.py`.
- **A porta:** a base da gestão da comissão (`pode_gerir_comissao`), a mesma do ato. A permissão de julgar não é exigida e não basta.
- **O que quem instrui vê:** a fundamentação e os documentos, só se pode anexar documento (a base e a permissão de consultar inscrições). A presidência sem essa permissão anexa só o parecer. Decisões do usuário de 18/12.
- **O que não alcança:** a admissibilidade e a decisão, em nenhum estado.
- **A trilha:** a leitura por quem instrui entra, como `RECURSO_INSTRUCAO_LER`, com a base e o escopo, sem conteúdo.
- **A linha de Minhas atividades e do Centro:** volta a ser ação para quem conduz, e leva à tela nova. A linha impedida e `RAZAO_DA_INSTRUCAO_SEM_JULGAR` saem.

## O que a implementação encontrou, e não decidiu

*18/12/2026. Registro, e não escopo: espera decisão do usuário.*

**O caso:** no cenário de treinamento C08, o recurso admitido ataca a **publicação**, e não um Resultado individual. Ele não tem parecer a anexar; só documento. A presidência sem a permissão de consultar inscrições não anexa documento (Q-INS-2).

**O efeito:** para ela, a linha *"Instruir 1 recurso admitido"* de Minhas atividades pede ação e leva a uma tela honesta, que diz:

- que não há parecer a anexar;
- que anexar documento exige a permissão de consultar inscrições.

A tela não mente, mas a linha pede uma ação que a presidência não pode praticar naquele recurso. É o que a FR-9840 da 196 proíbe: nenhum link deve levar a uma tela em que a pessoa não pode praticar o ato.

**As saídas possíveis:**

- **A. Manter:** a tela explica o que falta.
- **B. Contar à parte:** para quem conduz sem a permissão de consultar inscrições, a providência conta só os recursos contra Resultado individual. Os recursos contra a publicação ficam *Impedidas* para essa pessoa, dizendo que quem anexa é quem consulta inscrições (o Gestor).
- **C. Rever a Q-INS-2:** deixar a presidência anexar documento. É decisão de acesso, e pede spec.

O padrão já testado (Resultado eliminado com parecer) não é afetado: ali a presidência anexa o parecer.

### Decidido (18/12/2026)

O usuário escolheu a saída B, com uma condição:

> Use a saída B quando houver documento necessário à instrução que somente o Gestor possa anexar.
> [...] Se o recurso já estiver suficientemente instruído, não crie pendência apenas pela ausência
> de anexo.

- **O que foi feito:** a pendência passou a ser o que o GPS sabe que falta, o parecer atacado ainda não anexado (FR-9964 da 197). O C08 não gera linha para ninguém. A página do Edital ganhou *Recursos a instruir* para anexar por iniciativa (FR-9965).
- **O que não dispara:** a saída B. O GPS não sabe quando um documento é necessário, porque a fundamentação é texto livre, e nenhum sinal foi inventado. Se um dia o recurso declarar o documento que cita, a saída B passa a ter onde se apoiar.
