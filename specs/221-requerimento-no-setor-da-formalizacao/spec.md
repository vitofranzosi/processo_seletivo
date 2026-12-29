# Feature Specification: O Requerimento de Matrícula no setor da formalização

**Feature Branch**: `claude/auditoria-formalizacao-gps-b8fb56`, sobre a `218`, a `219` e a `220`

**Created**: 2026-12-24

**Status**: Especificada, planejada e implementada em 24/12/2026. Espera o merge e a confirmação das propostas.

**Input**: decisão do usuário de 24/12/2026, sobre o item E1 da
[auditoria da formalização](../../doc/auditoria-formalizacao-2026-12-24.md): *"Sim, incluir"*.

> **Numeração reservada:** os requisitos funcionais de doze mil trezentos e dez a doze mil trezentos e sessenta e nove, os
> critérios de cinco mil novecentos e sessenta a cinco mil novecentos e setenta e nove, e os de experiência de três mil
> setecentos e cinquenta a três mil setecentos e sessenta e nove. As decisões começam em `D-001`. Um requisito de outra
> feature é citado pelo identificador e pela feature.

## Por que esta feature existe

Quem formaliza a matrícula recebe os documentos de quem foi aceito e **não recebe o Requerimento de Matrícula**, que tem a
filiação, a identidade e o endereço de que ele precisa. O Requerimento só sai pela planilha, com outro papel, que vale para
todos os Editais da unidade. Na auditoria, uma pessoa designada não teria como terminar o trabalho sozinha.

### O que muda

A presidência pode incluir o Requerimento no que o setor recebe, como já faz com cada documento. Incluído, ele aparece na
relação, abre na página da pessoa e vai no pacote, em PDF.

### O que fica fora

- **A planilha de matrícula** e o papel Exportador: continuam como estão. Ela serve à importação em lote.
- **Conferir ou corrigir o Requerimento**: o setor lê. Quem declara é a pessoa.
- **Guardar o PDF**: ele é gerado quando se pede e descartado.
- **Qualquer dado novo**: nada se pergunta a mais a ninguém.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A presidência inclui o Requerimento (Priority: P1)

A presidência abre "Documentos para a formalização". Entre os documentos está o Requerimento de Matrícula, com o que ele
leva e o que fica de fora. Ela marca, escreve o motivo e grava.

**Why this priority**: sem a escolha, nada sai. É a minimização da `117`.

**Independent Test**: num Edital que pede o Requerimento, incluí-lo e conferir a versão, o histórico e a trilha.

**Acceptance Scenarios**:

1. **Given** um Edital que pede o Requerimento, **When** a tela abre, **Then** ele é a última opção, desmarcada.
2. **Given** um Edital que não o pede, **When** a tela abre, **Then** a opção não existe.
3. **Given** o atalho dos pedidos na convocação, **When** usado, **Then** o Requerimento **não** é marcado.
4. **Given** uma definição anterior a esta spec, **When** o setor abre a página, **Then** nada mudou para ele.

### User Story 2 - O setor lê e baixa o Requerimento (Priority: P1)

Renata abre a página de Bernardo. O Requerimento está junto dos documentos. Ela o lê ao lado, baixa, ou exporta o pacote
com ele dentro.

**Why this priority**: é o que faltava para terminar a formalização numa tela só.

**Independent Test**: com o Requerimento incluído, abrir, baixar e exportar, e conferir os dados e a trilha.

**Acceptance Scenarios**:

1. **Given** o Requerimento enviado, **When** Renata abre a página da pessoa, **Then** lê *declarado pela pessoa* e pode
   vê-lo e baixá-lo.
2. **Given** o pacote, **When** aberto, **Then** a pasta da pessoa tem `‹Nome› - Requerimento de Matrícula.pdf`, e as duas
   relações têm a linha dele.
3. **Given** o PDF, **When** lido, **Then** não traz cor ou raça, necessidade específica nem renda, e diz que não os traz.
4. **Given** alguém sem designação no Edital ou no Perfil, **When** tenta o endereço, **Then** recebe a recusa da `117`.
5. **Given** a definição sem o Requerimento, **When** alguém designado monta o endereço dele, **Then** é inexistente.

### User Story 3 - O Requerimento atualizado volta para o setor (Priority: P2)

Bernardo foi aceito e exportado. Depois, a comissão o chama por outra lista; nessa chamada ele atualiza o endereço e é aceito
de novo. O setor o vê em *A exportar*, com a razão.

> Quem já foi aceito **não atualiza** o Requerimento fora de uma chamada em aberto: a `189` só o permite enquanto há uma
> convocação esperando resposta. Por isso a atualização sempre passa por uma chamada nova.

**Why this priority**: sem isso, o setor formaliza com dado velho.

**Independent Test**: exportar, chamar de novo, atualizar, aceitar e abrir a página do setor.

**Acceptance Scenarios**:

1. **Given** alguém já exportado com o Requerimento, **When** o atualiza numa chamada nova e é aceito, **Then** volta a *A
   exportar*, com *"Requerimento de Matrícula (a pessoa o atualizou depois do último pacote)"*.
2. **Given** o arquivo gerado diferente entre a verificação e o download, **When** o setor baixa, **Then** é recusado como
   verificação defasada.

### Edge Cases

- **Aceito sem Requerimento enviado** (aceite anterior à `211`): a linha diz *não apresentado*, e a pessoa sai no pacote com
  o resto.
- **Rascunho**: não é declaração. Não aparece como disponível.
- **Atualização começada e não enviada** (legado): vale o último enviado.
- **Definição só com o Requerimento**: vale, e o pacote sai só com ele.
- **Retificação que deixa de pedir o Requerimento**: a opção continua, porque as chamadas anteriores o pediram, como a `117`
  faz com o documento retirado.
- **Nome ou texto com caractere que a fonte não tem**: o PDF sai com o substituto, e não falha.

## Requirements *(mandatory)*

### A. A escolha

- **FR-12310**: Quando alguma versão publicada do Edital pede o Requerimento de Matrícula, ele MUST ser oferecido na
  definição, por último e desmarcado. Sem pedido, MUST NOT aparecer.
- **FR-12311**: Só a base que grava a definição da `117` (FR-3654) MUST poder incluí-lo. A inclusão MUST ser uma versão da
  definição, com motivo, autor e histórico, como qualquer outro documento.
- **FR-12312**: Nenhuma definição existente MUST passar a incluí-lo, e o atalho dos pedidos na convocação MUST NOT marcá-lo.
- **FR-12313**: A tela MUST dizer, junto da opção, o que ele leva e o que fica de fora.

### B. O documento

- **FR-12320**: O documento MUST ser um PDF gerado pelo GPS a partir do Requerimento **enviado** mais recente da pessoa, com
  Edital, Perfil, nome, protocolo, CPF, os campos declarados, a data do envio e a do aceite da declaração.
- **FR-12321**: Ele MUST NOT trazer cor ou raça, necessidade específica nem faixa de renda, e MUST dizer que esses dados não
  constam.
- **FR-12322**: Campo que a pessoa não declarou MUST sair como *não informado*.
- **FR-12323**: O mesmo Requerimento MUST gerar sempre o mesmo arquivo, byte a byte. Nada do momento da geração entra nele.
- **FR-12324**: O arquivo MUST NOT ser gravado em lugar nenhum. MUST ser PDF/A, como os demais documentos do GPS.

### C. No setor

- **FR-12330**: Incluído na definição, o Requerimento MUST aparecer na relação e na página da pessoa, e poder ser visto,
  baixado e exportado, pelo mesmo predicado de acesso da `117` (FR-3664): papel, designação, Perfil e pessoa apta. Fora
  dele, MUST ser inexistente.
- **FR-12331**: Nenhuma tela, relação ou endereço do setor MUST mostrar dado do Requerimento. Só o PDF os traz.
- **FR-12332**: A tela e as relações MUST dizer que ele foi *declarado pela pessoa* e que não há conferência. O sinal de
  conferido MUST NOT ser usado.
- **FR-12333**: Sem Requerimento enviado, a situação MUST ser *não apresentado*, e a pessoa MUST NOT ficar fora do pacote por
  isso.
- **FR-12334**: O nome no pacote segue a `220`, e o limite de tamanho MUST contar o documento.
- **FR-12335**: Um Requerimento mais novo que o do último pacote MUST devolver a pessoa a *A exportar*, dizendo que a pessoa o
  atualizou (complementa a FR-12205 da `218`).
- **FR-12336**: O resumo da verificação MUST cobrir o Requerimento: qualquer mudança dele entre os dois passos é verificação
  defasada (FR-3689 da `117`).
- **FR-12337**: A nota de que o Requerimento sai por outra porta (FR-12254 da `218`) MUST aparecer só enquanto ele não estiver
  na definição, e dizer que a presidência pode incluí-lo.

### D. Trilha

- **FR-12340**: Ver e baixar MUST gravar os eventos da `117`, sob o Requerimento, e aparecer na trilha do Edital. O registro
  do pacote MUST guardar o identificador e o resumo dele. Nenhum valor declarado MUST ir para trilha, log, endereço ou
  mensagem (FR-401 da `029`).

### Diretrizes de texto e de tela

- **UX-3750**: O nome na tela e no arquivo é *Requerimento de Matrícula*.
- **UX-3751** *(revista pela `242` em 2026-12-29: diz também os dados do responsável legal, de quem tem menos de 18 anos)*: A opção na definição diz: *"Leva CPF, filiação, documento de identidade, contato e endereço. Cor ou raça,
  necessidade específica e renda não vão."*
- **UX-3752**: O sinal é o de *enviado*, com a palavra *Declarado*.

### Key Entities

- **Definição dos documentos** (`117`): ganha um valor possível na lista. Sem coluna nem tabela nova.
- **Requerimento de Matrícula** (`029`): lido, nunca escrito.

## Success Criteria *(mandatory)*

- **SC-5960**: Em teste, com o Requerimento incluído, a pessoa designada o vê, baixa e exporta; cada um dos demais papéis é
  recusado.
- **SC-5961**: Em nenhum teste os três dados da FR-12321 aparecem no PDF, e nenhum dado declarado aparece em tela, relação,
  endereço ou trilha.
- **SC-5962**: Duas gerações do mesmo Requerimento são idênticas.
- **SC-5963**: Um Edital com definição anterior produz a mesma página e o mesmo pacote de antes.
- **SC-5964**: A verificação e a montagem de 40 pessoas com o Requerimento terminam em menos de 30 segundos cada, e o número
  de consultas não cresce com o de pessoas.

## Decisões

### D-001 — Uma opção da definição, e não uma configuração à parte

O usuário decidiu que a presidência o inclui, *"como faz com os documentos"*. Usar a mesma definição dá motivo, versão,
histórico e trilha sem nada novo. Ele entra com um identificador fixo, porque não é Documento Exigido do Edital. Rejeitada: uma
marca própria no Edital, que pediria migration e uma segunda regra de vigência.

### D-002 — Três dados sensíveis ficam de fora

**Proposta.** Cor ou raça, necessidade específica e renda não são precisos para identificar nem para localizar a pessoa, e a
Constituição manda minimizar. Eles continuam na planilha, para a importação. **Se o Registro Acadêmico disser que precisa
deles**, a mudança é uma lista num lugar só.

### D-003 — Gerado na hora, com o resumo do que saiu

O documento da inscrição tem um resumo gravado no envio; o Requerimento não tem arquivo, e por isso não há com que comparar. O
que se garante é que o pacote é o verificado: o resumo é o do arquivo gerado na verificação, e o download o refaz e compara.
Guardar o PDF criaria um acervo do dado mais concentrado do sistema, que a `031` recusou.

### D-004 — A atualização devolve a pessoa

**Proposta**, na linha da D-002 da `218`: volta quem tem algo que o setor não tem. Uma atualização é outro Requerimento, e só acontece numa chamada nova.

### D-005 — O atalho não o marca

**Proposta.** O atalho marca documentos. Este junta CPF, filiação e endereço, e a escolha precisa ser deliberada.

### D-006 — Nenhuma mudança na planilha

Ela tem outra finalidade, a importação em lote, e outro formato. O setor que recebe o PDF pode não ser quem importa.

## Operação e ajuda *(mandatory)*

1. **Cria responsabilidade operacional?** Não. A presidência já define os documentos; ganha uma opção.
2. **Gera pendência para Minhas atividades?** Nenhuma nova. Incluir o Requerimento depois de um pacote, ou a pessoa
   atualizá-lo numa chamada nova, devolve gente a *A exportar*, e a atividade da `218` já conta isso.
3. **Altera um fluxo existente?** Não muda passo nenhum.
4. **Muda tutorial ou ajuda contextual?** Os textos estão na própria tela. A Visão do Sistema e as Novidades descrevem a
   formalização depois do merge das quatro specs, numa atualização só.
5. **Pede procedimento novo?** Validar a P-1 com o Registro Acadêmico antes de produção.

## Assumptions

- **P-1**: o Registro Acadêmico não precisa dos três dados sensíveis no PDF. A confirmar com o setor.
- **P-2**: o aviso de privacidade do Edital cobre a disponibilização ao setor, pendência que a `117` já registrava.

## Requisitos que esta spec revê

| Requisito | O que passa a valer |
|---|---|
| FR-3673 da `117` | O Requerimento, quando na definição, sai como documento. Os dados dele continuam fora da página e das relações |
| FR-400 da `029` | Segunda porta de leitura: a pessoa designada, só dos aptos e dos Perfis dela, sem listagem dos dados |
| FR-12254 da `218` | A nota aparece só enquanto o Requerimento não está na definição |

A FR-404 da `029` não muda: ela veda planilha, arquivo de importação e chamada a sistema acadêmico.
