# Implementation Plan: A ocupação de vagas que se explica

**Spec**: [spec.md](spec.md)

## Como

Nenhuma conta nova. `interface/vagas_explicadas.py` junta quatro leituras que já existem e escreve as frases:

| O que a tela diz | De onde vem |
|---|---|
| Vagas, com ocupante, a ocupar, não preenchidas | a última definição registrada (`016`, `155`) |
| Quantas vagas a lista tem hoje | `efetivas_de_hoje` (`155`) |
| Quem não foi habilitado, quem saiu, quem ocupa pela ampla, quem está na fila | os fatos que `leitura_da_vaga` (`155`) já calculava e descartava |
| O que se espera e o próximo passo | a derivação do Centro e da condução (`127`, `267`) |

O botão que define abre a conferência de todas as listas, que já existe (`049`). Nenhuma rota, permissão, tabela ou chave nova.

## A conferência antes de definir

`interface/vagas_a_definir.py` põe nome nas pessoas da conta que o comando já fazia. A conta passa a devolver quem ocupa, e não só quantos (`quem_ocupa`, de onde `contar` tira os números). A rota que gravava no clique ganha a leitura: abrir mostra, e o envio leva a assinatura, conferida sob a trava do Processo pelo mesmo caminho do gesto de todas as listas. As tabelas, a moldura e a diferença de nomes são as de "Quem avança" (`273`). Nenhuma rota, tabela, permissão ou chave nova.

## Custo

A orientação relê os mesmos atos para cada lista. A página passa a abrir a memória da `247`, e quatro leituras puras entram nela: o estado da classificação, as faixas vigentes, quem avançou e as causas de desatualização. Os comandos continuam lendo tudo do banco.

## Verificação da Constituição

- **Publicação imutável e nada se exclui**: a tela só lê.
- **Negar por padrão**: as ações continuam com as condições e permissões de antes, e o comando as confere de novo.
