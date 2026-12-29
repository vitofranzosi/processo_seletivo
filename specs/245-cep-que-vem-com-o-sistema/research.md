# Research: A base de CEP vem com o sistema

## D-001 — A base vem com o sistema

Três caminhos foram comparados:

| Caminho | Quem age no servidor | Por que não, ou por que sim |
|---|---|---|
| O temporizador baixa a base sozinho | ninguém, se a rede deixar | Depende de a VM alcançar o GitHub, e a falha voltaria a pedir terminal |
| Botão na página de diagnóstico | o Administrador, todo mês | Ainda depende de alguém lembrar, e baixa 379 MB num gesto de tela |
| **Arquivo no repositório** | **ninguém** | 13 MB, sem rede, sem tabela, sem rotina. Escolhido |

A consulta direta a um serviço de CEP continua recusada pela decisão 009 da `029`: mandaria para fora o CEP de candidatos identificados.

## D-002 — Um arquivo só, com uma entrada por começo de CEP

Medido em 29/12, com os 1.209.311 CEPs: `.zip` comum com 876 entradas, 12,9 MB, cerca de 2 ms por consulta, nada na memória do processo. Comprimir com LZMA pouparia 2,4 MB e dependeria de um módulo que nem todo Python traz.

## D-003 — A tabela sai, em vez de ficar vazia

Deixá-la manteria duas respostas possíveis para o mesmo CEP e um comando que ninguém deve rodar. CEP é dado de referência, e não ato: a `0004` já registrava isso.
