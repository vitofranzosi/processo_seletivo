# Contrato: o arquivo do catálogo (`backend/processo_seletivo/guia/tutoriais.toml`)

Os campos e as regras estão em [data-model.md](../data-model.md). Este contrato fixa a forma no arquivo
e o que a leitura e os guardiões respondem.

## Forma

```toml
# O Guia do GPS (spec 203). Uma tabela [[tutorial]] por tarefa, na ordem do certame.
# Leia doc/curadoria-do-guia.md antes de escrever. O rascunho é da equipe (FR-10742).

[[tutorial]]
id = "exemplo-de-forma"
titulo = "Fazer a tarefa"
resumo = "Quando a tarefa se faz, numa ou duas frases."
papeis = ["presidencia"]
cenario = "C08"
specs = ["018"]
palavras_de_busca = ["outra forma de dizer"]
documentacao = "ancora-da-documentacao"
antes = "O que precisa estar pronto."
depois = "O que acontece, e quem age em seguida."

[[tutorial.passo]]
texto = "Em «Rótulo da seção», abra «Rótulo do botão»."
tela = "interface:minhas-etapas"

[[tutorial.passo]]
texto = "Confira e escolha «Outro rótulo»."
tela = "interface:detalhe"
papeis = ["presidencia"]

[[tutorial.passo]]
texto = "Em «Cronograma», acrescente os eventos."
tela = "interface:compor-etapa"
parametros = { etapa = "cronograma" }    # uma rota, seis telas: o que as distingue
```

*O bloco acima mostra a forma; nenhum destes valores é um tutorial.* Na entrega desta spec o arquivo
tem só o cabeçalho de comentário: o catálogo da release nasce vazio, e a leitura do arquivo vazio
devolve uma tupla vazia, sem erro.

## Leitura (`guia.catalogo.ler`)

- Devolve os tutoriais na ordem do arquivo.
- Recusa com `CatalogoInvalido`, dizendo o número e o `id` do tutorial e o campo: TOML inválido; tabela
  que não seja `[[tutorial]]`; campo obrigatório ausente; campo desconhecido (inclusive qualquer campo de
  imagem); `id` repetido ou fora do formato; papel de passo fora dos papéis do tutorial; « sem »;
  rótulo vazio ou com algarismo.
- Guarda o resultado, e a falha, até o arquivo mudar (como `novidades.catalogo.notas`).

## Disponibilidade (`guia.catalogo.disponiveis()`)

Os tutoriais lidos cujas configurações declaradas estão todas ligadas no ambiente. Sem consulta ao
banco.

## Guardiões (suíte)

Cada reprovação é uma linha: `‹id do tutorial›, passo ‹n›: ‹o que falta›` (FR-10717). Exemplos da forma:

- `decidir-recurso-demonstrativo, passo 2: a tela "interface:recurso-s" não existe`
- `decidir-recurso-demonstrativo, passo 3: «Quem faz o quê neste Editall» não está na tela para Presidência no C08`
- `decidir-recurso-demonstrativo: depende de VERIFICACAO_POR_VIDEO, desligada em produção`
- `decidir-recurso-demonstrativo, passo 1: Julgador de recursos não alcança "interface:minhas-etapas" no C08 (resposta 404)`

| Guardião | Requisito | Onde |
|---|---|---|
| forma, limites, vocabulário, sem imagem | FR-10706, FR-10707, FR-10709, FR-10741 | `tests/guia/test_catalogo.py` (sem banco) |
| rota existe e é da gestão; papel, cenário, âncora, spec existem | FR-10710, FR-10713 | `tests/guia/test_catalogo.py` (sem banco) |
| configuração declarada ligada em produção | FR-10715 | `tests/guia/test_producao.py` (subprocesso, R-005) |
| rótulo na tela, alcance, renderização como em produção | FR-10711, FR-10712, FR-10716 | `tests/guia/test_conferencia_nos_cenarios.py` (PostgreSQL, um cenário por caso) |
| o catálogo da release passa vazio; o demonstrativo passa; cada reprovação reprova | FR-10718 | `tests/guia/test_demonstrativo.py` |

Os três primeiros grupos rodam sobre o catálogo da release **e** sobre o demonstrativo; o último prova
que eles reprovam.
