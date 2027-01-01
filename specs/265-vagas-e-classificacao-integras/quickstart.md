# Procurar os registros anteriores à 265

O comando lista as vagas reservadas que passaram à ampla concorrência, e as classificações gravadas sem ninguém, quando ainda havia gente por decidir. **Só lê**: abre uma transação que o próprio PostgreSQL impede de gravar, e pode ser repetido.

## Como executar

Na homologação, que roda em Docker Compose, na pasta do projeto e já com a versão que traz o comando:

```bash
docker compose exec app python manage.py inventariar_atos_antes_da_hora
```

Onde a instalação segue o manual de implantação em Ubuntu:

```bash
sudo ps-manage inventariar_atos_antes_da_hora
```

## Como ler

São duas listas, cada uma com o total. Cada linha traz o Edital, o Perfil, a lista, a data do ato e o motivo. A saída não tem nome, CPF nem protocolo.

| O que a linha diz | O que conferir |
|---|---|
| `N na classificação, sem definição de até onde se chamava` | Se essas pessoas ocupariam as vagas que passaram |
| `N chamadas à Etapa seguinte, ainda sem resultado nela` | O resultado que elas tiveram depois |
| `N com recurso sem resposta` | A decisão do recurso, e se ela mudava quem ocupa a vaga ou a composição da lista |
| `N inscrição(ões) sem eliminação na data` | Se alguma teve resultado depois, ou se ficou fora por um corte anterior |

## O que a saída não prova

- **Toda linha é a conferir, e não erro confirmado.** Parte das pessoas pode já ocupar vaga pela ampla, ter ficado fora por um corte anterior, ou ter recorrido de algo que não mudava a lista.
- **Total zero não prova que nada houve.** O comando não procura classificação ou sorteio desatualizado no dia, quem ainda esperava avaliação antes de classificar uma lista que saiu com gente, nem reavaliação determinada.
- **Só vê classificação vazia que ainda vale.** A que já foi refeita não aparece.
- **Só vê vaga que passou pela regra do saldo.** A que passou por decisão expressa da comissão não aparece.

O comando não corrige nada, e nenhuma alteração retroativa está autorizada. O que fazer com cada caso é decisão da instituição.
