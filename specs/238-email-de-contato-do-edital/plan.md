# Implementation Plan: Contato do Edital e direcionamento das respostas

**Branch**: `238-email-de-contato-do-edital` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

## Summary

O Edital ganha quatro campos de raiz, que entram no conteúdo publicado nos degraus 33 e 34 (o horário veio depois, na decisão 11). Deles saem o item e a linha do resumo do PDF, a página
pública, a linha de dúvidas das mensagens e o `Reply-To`. O `PORTAL_ATENDIMENTO` sai, e o canal passa a ser o do Edital ou o da unidade.

## Technical Context

Python 3.13, Django 5.2, PostgreSQL. Duas migrations que só acrescentam colunas com padrão constante. Sem dependência, permissão ou chave novas.

## Constitution Check

- **II**: fonte única no conteúdo publicado; muda por Retificação; o acervo se lê "não declarado", e nenhum documento é refeito.
- **III**: nenhuma permissão nova; a trilha é a dos atos que já existem.
- **IV**: a obrigatoriedade é do domínio, na criação, na publicação e na Retificação.
- **V**: uma regra para o contato, uma para o `Reply-To` e uma para o canal.

## Decisões técnicas

- **T-1. Três chaves planas**, como o lugar da convocação da `217`: `contactEmail` (`null` ou endereço), `contactPhone` (`""` ou formatado) e
  `contactPhoneIsWhatsapp`. Um objeto nulo exigiria caminho próprio na Retificação do Edital que nunca o declarou.
- **T-2. `editais/domain/contato.py`** é a regra: conferir, ler do conteúdo, escrever o item e a linha do resumo. Usa o validador de endereço da
  `identidade` e o de telefone da `206`, sem cópia.
- **T-3. `publicacoes/application/atendimento.py`** resolve o contato vigente e devolve a `Identificacao` da unidade com o canal já certo. Quem
  citava `da_unidade(...).canal()` troca uma chamada e mantém o resto.
- **T-4. `shared/correio.py`** ganha `responder_a`, a única regra do `Reply-To`. Todo remetente a chama, e o guardião
  `tests/test_situacoes_de_mensagem.py` reprova o que não chamar.
- **T-5. `portal/canal_da_conta.py`** resolve o canal da conta, de forma preguiçosa: página que não o mostra não consulta o banco.
- **T-6. A falta só impede a publicação**; a Retificação de Edital que nunca o declarou passa. Apagar o e-mail declarado é recusado na
  Retificação, por comparação com a versão de base.
- **T-7. A máscara do telefone** passa a servir a dois campos, no mesmo arquivo.

## Project Structure

| Área | O que muda |
|---|---|
| `processos/` | colunas, migration, criação, serializers |
| `editais/` | `domain/contato.py`, validação, mutabilidade, identificação, API do rascunho, modelos do GPS |
| `publicacoes/` | snapshot, elevação, rótulos, documento nas duas apresentações, `application/atendimento.py` |
| `interface/` | criação, Identificação, Revisão, Retificação, página do Edital, Unidades |
| `portal/` | página da seleção, canal da conta, cancelamento |
| `avisos/`, `convocacao/`, `inscricoes/`, `identidade/`, `coincidencias/`, `diagnostico/` | canal e `Reply-To` |
| `config/`, `doc/`, `implantacao/` | sai o `PORTAL_ATENDIMENTO` |

## Complexity Tracking

Nenhuma violação.
