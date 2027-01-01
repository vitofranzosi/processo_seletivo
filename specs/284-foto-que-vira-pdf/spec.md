# Feature Specification: A foto do documento vira PDF no celular

**Feature Branch**: `claude/284-foto-que-vira-pdf`

**Created**: 2027-01-01

**Status**: autorizada pelo usuário em 01/01/2027, como o passo 1 do parecer de digitalização pelo celular (PR #871).

> **Faixa de identificadores.** Abre em **FR-19000**, **SC-12000** e **UX-7400**.

## Por que esta feature existe

Quem só tem o documento em papel o fotografa. O campo só aceitava PDF: a pessoa lia que o arquivo era uma imagem e recebia um passo a passo para converter, com três aplicativos e uns dez toques por documento.

O protótipo mostrou que o próprio celular monta o PDF, e o usuário o aprovou num iPhone. De perto e com luz, a foto simples se lê tão bem quanto a recortada (99,5% e 99,6% das palavras, em fotos simuladas). O recorte automático é o passo 2, e não entra aqui.

## User Scenarios

### US1 — Fotografar, conferir e anexar (P1)

1. **Given** um celular, **When** a pessoa toca em "Tirar foto" e fotografa, **Then** vê a página e a pergunta se o documento está inteiro e legível.
2. **When** ela toca em "Sim, anexar", **Then** o documento aparece anexado, em PDF, com o nome dele.
3. **When** ela toca em "Tirar outra", **Then** a nova foto substitui a anterior.

### US2 — Frente e verso num arquivo só (P1)

1. **When** a pessoa acrescenta o verso, **Then** as duas páginas vão no mesmo PDF, e ela pode girar, reordenar e excluir.

### US3 — Quem já tem a foto, ou está no computador (P2)

1. **When** a pessoa escolhe uma foto no campo de arquivo, **Then** passa pela mesma conferência.

### Edge Cases

- **Quem já tem o PDF**: escolhe o arquivo, e ele segue sem mudar um byte. A tela lembra que documento com assinatura digital vai no PDF original.
- **Sem JavaScript, ou navegador sem os recursos**: o campo continua pedindo só PDF, e a recusa da foto continua ensinando a converter.
- **Foto que o aparelho não abre**: a tela diz, e oferece outra.
- **Cancelar com páginas prontas**: pergunta antes de descartar. Cancelar enquanto a foto é preparada não a traz de volta.
- **Outro documento subindo**: a lista se redesenha por trás, e a conferência aberta fica.
- **"Revisar" ou a troca de modalidade esperando outro arquivo**: começar uma foto desfaz a espera. A página não segue sozinha por baixo da conferência, e a tela diz se a modalidade não mudou.
- **Esc repetido**: a janela não se fecha com páginas dentro.
- **Duas fotos escolhidas antes de a página acabar de carregar**: conferem-se uma a uma.
- **O documento deixou de ser pedido**: a tela diz, e nada sobe.
- **Páginas demais**: passando do limite do envio, a tela pede que se exclua uma, antes de enviar.
- **Foto deitada pela câmera**: sai em pé. De cabeça para baixo, a pessoa gira.
- **Fechar a página durante a conferência, ou com um envio que falhou**: o navegador pergunta. A foto não fica guardada no aparelho pelo GPS.

## Requirements

- **FR-19000**: Em tela de toque, cada documento da inscrição MUST oferecer "Tirar foto", que abre a câmera do aparelho.
- **FR-19001**: A foto, da câmera ou do campo de arquivo, MUST virar PDF no próprio aparelho. O servidor MUST continuar a receber só PDF, com as mesmas conferências.
- **FR-19002**: Nenhuma foto MUST sair do aparelho, e nada MUST ser anexado, antes de a pessoa conferir a página e confirmar.
- **FR-19003**: A conferência MUST permitir ampliar, girar, tirar outra, acrescentar página, mudar a ordem, excluir e cancelar.
- **FR-19004**: Várias fotos MUST ir num PDF só, na ordem mostrada.
- **FR-19005**: O PDF montado MUST NOT levar lugar, data nem aparelho da foto.
- **FR-19006**: O PDF que a pessoa escolhe MUST seguir sem nenhuma alteração.
- **FR-19007**: O PDF montado MUST entrar na mesma fila de envio dos outros arquivos, com a mesma espera, o mesmo aviso de falha e o mesmo "Tentar de novo".
- **FR-19008**: O arquivo MUST levar o nome do documento.
- **FR-19009**: Sem JavaScript, ou sem os recursos no navegador, o campo MUST continuar como era.
- **FR-19010**: Acima do limite de tamanho, a tela MUST dizer e MUST NOT enviar.
- **FR-19011**: Começar uma foto MUST desfazer a saída que esperava outro arquivo, e sair com foto por anexar MUST perguntar antes.
- **UX-7400**: A conferência MUST mostrar uma pergunta só e MUST NOT mostrar configuração de imagem.
- **UX-7401**: Ao fechar, o foco MUST voltar ao documento.

## Success Criteria

- **SC-12000**: Anexar um documento em papel pede quatro toques, sem sair do GPS: tirar foto, fotografar, usar a foto e anexar.
- **SC-12001**: A política de segurança de conteúdo do portal não muda, e nenhuma biblioteca entra.

## Fora do escopo

O recorte automático e a câmera ao vivo, que esperam um Android simples e a resposta sobre a origem do modelo. Os documentos da convocação e o Requerimento de Matrícula assinado, que têm telas de envio próprias e continuam a pedir PDF. Aviso de foto tremida ou escura: as medidas do protótipo são de fotos simuladas, e um aviso errado confundiria.
