# Implementation Plan: A vaga confirmada diz o que é e o que vem depois

**Spec**: [spec.md](spec.md)

## Resumo

Duas partes. A primeira é só apresentação no portal. A segunda (US3) cria uma tabela append-only, um ato e uma tela da comissão.

| Arquivo | O que muda |
|---|---|
| `portal/atendimento.py` | `_vaga_confirmada`, `trechos_depois_da_vaga`, o título e o passo do atendimento |
| `portal/desfecho.py` | As frases do aceite e da regularização; *"Parabéns"* |
| `portal/situacao.py` | O rótulo do aceite; a ação do acompanhamento |
| `portal/views.py` | `_proximas_datas`, sobre a leitura do Cronograma que já existe |
| `portal/_vaga_confirmada.html` | O bloco, em parcial próprio |

| `convocacao/models.py`, `migrations/0015` | `TextoDepoisDaVaga`, com gatilho, e a entrada em `TABELAS_APPEND_ONLY` (de 99 para 100) |
| `convocacao/application/depois_da_vaga.py` | A leitura do texto vigente e o ato de escrever |
| `interface/views_depois_da_vaga.py`, `depois_da_vaga.html` | A tela da comissão, a partir da convocação |

A conferência da gestão muda junto, porque lê as mesmas frases (`interface/camadas_do_portal.py`).

## Constituição

- **Publicação imutável**: o trecho é o texto publicado, sem edição.
- **Negar por padrão**: a rota nova pede a gestão da comissão, na view e no comando; a titularidade, no portal, é a da página.
- **Custo**: até três consultas a mais no portal, e só com a vaga confirmada; uma na tela da convocação, para quem gere. Não crescem com documentos nem convocações.

## `TextoDepoisDaVaga` (`convocacao`), append-only

| Campo | Regra |
|---|---|
| `id` | UUID |
| `edital` | FK, `PROTECT` |
| `perfil_id` | identidade publicada |
| `texto` | até 2.000 caracteres; vazio é a retirada |
| `criado_por`, `criado_em` | quem e quando |

O vigente é o último de `edital` e `perfil_id`. O comando trava o Processo, e por isso dois atos nunca têm o mesmo instante no mesmo Perfil.
