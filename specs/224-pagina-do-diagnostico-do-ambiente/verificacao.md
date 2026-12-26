# Verificação — 224

O que foi de fato executado em 24/12/2026, com o resultado como saiu, e o que **não** foi. A
implementação seguiu as alternativas marcadas como proposta na spec, e o usuário as confirmou no
mesmo dia, com os números de "Limites desta spec".

**O relatório em PDF saiu depois**, no mesmo dia, por decisão do usuário (D-010). As seções 1 a 5
registram o que foi executado quando ele ainda existia; a verificação depois do corte está na seção 9.

## 1. O que foi executado

Tudo na worktree, sobre a `222` em `4fbc0fa3b`, contra o PostgreSQL 16 local, com banco próprio
(`DB_NAME=ps_224_pagina`) e com os grupos `dev` e `navegador` instalados.

| O quê | Comando | Resultado |
|---|---|---|
| Lint | `uv run ruff check .` | `All checks passed!` |
| Formato | `uv run ruff format --check .` | `3045 files already formatted` |
| Conferência do Django | `manage.py check` | `System check identified no issues (0 silenced).` |
| Migrations | `manage.py makemigrations --check --dry-run` | `No changes detected` |
| Migrations aplicadas | `manage.py migrate --check`, no banco da demonstração | saiu com `0` |
| A suíte da feature | os 16 arquivos da tabela de apelidos de `rastreabilidade.md`, `-n 4 --dist worksteal` | `313 passed in 19.49s` |
| A suíte inteira, uma vez | `TEST_DB_ENGINE=postgresql DB_RUNTIME_USER=… DB_NAME=ps_224_pagina uv run pytest -n 4 --dist worksteal -q -rfEs` | primeira execução: `6 failed, 29047 passed, 33 skipped, 1 xfailed in 1423.49s (0:23:43)`; segunda, depois das correções: `29053 passed, 33 skipped, 1 xfailed in 1026.75s (0:17:06)` |

**As seis falhas da primeira execução eram os guardiões do repositório pedindo a declaração da
tela nova**, e nenhuma era defeito de comportamento:

| Guardião | O que pedia | O que foi feito |
|---|---|---|
| `interface/test_continuidade_dos_atos.py::test_toda_rota_que_aceita_post_esta_no_inventario` | as quatro rotas de POST no inventário da `198` | declaradas como administração, sem Edital; a do relatório, como "a resposta é um arquivo" |
| `interface/test_estaticos.py::test_nenhuma_sintaxe_de_template_nas_folhas_estaticas` | a folha tinha `%}` (de `100%}` e de `22%}`) | as duas regras reescritas sem o par de caracteres |
| `interface/test_folha_estatica.py::test_cada_folha_de_tela_e_carregada_so_por_quem_a_usa` | quem carrega a folha da tela | a página e a confirmação, declaradas |
| `interface/test_trilha_legivel.py::test_toda_operacao_auditada_tem_rotulo_na_trilha` | rótulo para as quatro operações da trilha | quatro linhas em `interface/views.py::OPERACOES` |
| `test_gramatica_das_portas.py::test_toda_tela_que_manda_pedir_usa_a_formulacao_canonica` | "Peça a verificação completa" lida como segunda redação de "a quem pedir" | a frase passou a "O primeiro passo é “Verificar tudo agora”." — na tela, no relatório e no contrato |
| `integration/convocacao/test_mensagem_da_convocacao.py::test_o_envio_da_convocacao_continua_em_comunicar` | a contagem das situações de mensagem, que ele repete | onze virou doze |

Depois das correções rodei os seis, a suíte da feature, os de acessibilidade, o de conformidade de
PDF/A e os três de documentação juntos: `4783 passed in 40.10s`. E então a suíte inteira de novo.

**Os 33 pulados** são os que o guia do repositório descreve para quem tem o grupo `navegador` e não
tem o `assistente`: os pares de vocabulário, a recusa por vendor, o E2E da Caixa, o tokenizer, a
fotografia e os bancos do piloto do design system, e o lote do veraPDF, que só grava sob demanda.
Nenhum é desta feature.

**A migration é uma só**, `diagnostico/0002_mensagem_de_teste`: cria a tabela `MensagemDeTeste`,
fora de `TABELAS_APPEND_ONLY`. A contagem `N de M` do provisionamento **não muda** com esta feature.

## 2. A página, no navegador

**Pela suíte** (`tests/navegador/test_jornada_do_diagnostico.py`, Chromium, 2 casos, passaram): a
jornada do item na barra ao relatório baixado, a 1280 px, com o gesto principal pelo teclado; e, a
375 px, cinco estados sem rolagem horizontal — sem execução, pronto, comprometido com uma evidência
sem espaço para quebrar, a confirmação da mensagem e a recusa por intervalo. Nenhuma violação da
política de conteúdo no console, em nenhum dos dois. As capturas da jornada estão em
[capturas/](capturas/): `01` a `04` a 1280 px, e `05` a 375 px.

**À mão, no navegador do aplicativo**, com o servidor local da entrada `diagnostico-224` do
`.claude/launch.json` (seletor de identidade desligado, provedor de homologação, e um servidor de
correio de mentira em `127.0.0.1:8225`), percorri o roteiro B do quickstart:

| Passo do roteiro B | O que vi |
|---|---|
| 2 — a primeira abertura | "Prontidão não comprovada", "Nenhuma verificação foi registrada", as oito capacidades "Não comprovada", e o aviso de que o ambiente não é de produção. O item na barra depois de "Assistente do Edital" |
| 3 — verificar tudo agora | "Verificação completa concluída às 12:44, em 1 segundo." O veredito "Ambiente comprometido", com duas críticas em falha e sete críticas sem evidência nomeadas e ligadas às linhas; "As 6 verificações operacionais não mudam esse resultado."; a contagem das 26 abaixo |
| 5 — capacidade comprometida | os cartões "Comprometida" dizem "Determinada por:" e levam à linha da verificação |
| 6 — a mensagem de teste | a confirmação com o destinatário, sem campo; o envio aceito; a mensagem lida no servidor de mentira, sem link, com a referência que a página mostra; "Chegou à caixa de entrada" → "Recebimento registrado.", e o quarto degrau operacional |
| 9 — o histórico | três linhas: a verificação completa, a mensagem e o recebimento, com o nome |
| 10 — a 375 px | `scrollWidth` 375 na página e na confirmação; um cartão por linha; os degraus empilhados |

**Não percorri à mão** os passos 1 (a recusa da demonstração), 4 (o intervalo), 7 (o limite) e 8 (o
relatório baixado pelo navegador): os quatro estão cobertos pela suíte. O relatório do banco da
demonstração eu gerei pelo caso de uso e li página a página: cinco páginas, com a ficha, o veredito,
as capacidades, as tabelas por grupo e o pé com a emissão.

**O passo 1 não é reproduzível como o quickstart o descreve.** Com o seletor ligado, nenhum papel
da demonstração tem a permissão, e a resposta é a recusa de autorização das páginas vizinhas — não
a frase "a demonstração não o alcança". Essa frase só aparece se um papel da demonstração tivesse a
permissão, e é o que `tel::test_a_demonstracao_com_a_permissao_ouve_que_a_pagina_e_da_entrada_institucional`
força para provar a segunda linha de defesa.

## 3. O que saiu diferente das tarefas

| Tarefa | O que mudou | Por quê |
|---|---|---|
| T002 | `Conclusao.pesam` já vinha da `222`. Acrescentei `consolidacao.encobertas`, e não mudei `concluir` | No "comprometido", `pesam` traz só as falhas. A `FR-12612` pede também as críticas sem evidência, depois delas. Uma função ao lado, com o mesmo predicado, não muda a saída do comando |
| T003, T004 | sem mudança de código | a `222` já aceitava a origem "pessoa" e o autor, com a restrição de banco e o teste dela |
| T013, T021 a T026, T041, T057, T092 | um arquivo de teste de tela, com 32 funções de teste (35 casos) | as tarefas já os punham no mesmo arquivo; os de acessibilidade ficaram junto dos blocos que conferem |
| T020, T027 | no arquivo `pag`, e não em dois arquivos | são a mesma leitura; a consistência com o comando é contra o registro que a `222` grava, caso a caso |
| T031 | a folha é `telas/diagnostico-do-ambiente.css` | os arquivos de `telas/` usam hífen |
| T059 | sem linha no inventário de negativas | a mensagem inexistente é recusada no caso de uso (`DomainError`, 404), e não por `Http404` na view: o inventário não a cobra, e a suíte inteira o confirmou |
| T030 | o cartão da capacidade diz "Determinada por:" e o nome de cada verificação | ver a revisão em `contracts/tela.md`, §3.5: o texto condicional do catálogo enganava num cartão "não comprovada" |
| T090 | a exclusão mora em `diagnostico/rotinas.py`, e o comando ganhou a quinta parte | o guardião de ponta só admite `rotinas` importado por comando, e o módulo que envia não é carregado pela limpeza |
| T093 | feita em 25/12, depois do merge do #737 | a curadoria das Novidades só admite nota com PR na `main`; o rascunho está na seção 8, e o texto publicado é o de `novidades.toml` |
| — | `tests/integration/diagnostico/test_gestos_como_producao.py`, que não estava nas tarefas | os gestos rodam com a role de runtime: a suíte conecta como superusuário, e a `222` avisou da armadilha |
| — | a fixture `correio_falso` passou a `tests/fixtures/correio_falso.py` e aprendeu a receber uma mensagem | a tela, a integração e a jornada no navegador usam o mesmo servidor de mentira |

## 4. O que mudou na `222`, e por quê

Nenhuma mudança na spec dela. No código e nos testes:

| Onde | O quê | Por quê |
|---|---|---|
| `diagnostico/application/leitura.py` | **A leitura consolidada passou a trazer o catálogo inteiro.** A verificação sem resultado em execução nenhuma entra como "não verificado" e passa pela consolidação | A `FR-12618` manda a página trazer todas as verificações. Sem isto, antes da primeira completa, a leitura dizia "pronto" de um ambiente em que a integridade dos documentos guardados, que é crítica, nunca tinha sido conferida. **Consequência dita:** com só a contínua executada, a página diz "não comprovado" e o `/diagnostico`, que lê só a contínua, pode dizer "pronto". Os testes da `222` passam sem alteração |
| `diagnostico/domain/consolidacao.py` | `encobertas`, e o predicado das críticas sem evidência extraído para as duas funções | `FR-12612`; nenhuma mudança no que `concluir` devolve |
| `diagnostico/application/saida.py` | dois nomes públicos, `ORDEM_DA_APRESENTACAO` e `SEM_ACAO`, para a ordem e o critério que eram privados | a página e o relatório apresentam na mesma ordem do comando sem copiar a tabela |
| `diagnostico/models.py`, `migrations/0002` | `MensagemDeTeste` | a tabela da `224` mora na app da `222`, como o data-model previa |
| `diagnostico/rotinas.py`, `limpar_registros_expirados` | a quinta parte da limpeza | `FR-12660` |
| `tests/test_diagnostico_e_ponta.py` | admite os dois módulos da página; `test_nenhuma_verificacao_envia_mensagem` excetua o módulo da mensagem de teste; dois casos novos | `D-001` e `D-005` da `224`: a lista continua fechada, e o guardião passa a provar que nenhuma verificação importa o módulo que envia |
| `tests/integration/diagnostico/conftest.py` | o correio falso saiu para `tests/fixtures/` | reuso |
| `tests/integration/diagnostico/test_rotinas_e_limpeza.py` | "quatro partes" virou "cinco" | a parte nova |

## 5. A revisão de código

`/code-review` no nível alto, sobre o diff não commitado, em duas passadas. **Um achado de
correção, corrigido:** o relatório podia imprimir o endereço de e-mail de quem o gerou, quando a
entrada institucional não trazia nome (`FR-12653`; o contrato diz "endereço de e-mail de pessoa:
nenhum"). Passou a `relatorio.quem_gerou`, com o caso
`rel::test_quem_nao_tem_nome_nao_aparece_pelo_email`.

Dois candidatos da revisão foram **testados e não se confirmaram**: os gestos cabem nos privilégios
da role de produção (virou o teste `prd`), e um texto de evidência de 300 caracteres sem espaço não
derruba a composição do relatório.

Durante a implementação, antes da revisão, os testes acusaram um defeito que corrigi: com o
servidor recusando a conta, o envio deixava a conexão aberta. `_despachar` passou a fechá-la em toda
saída.

## 6. O que o usuário confirmou depois, e o que segue sem resposta

| O quê | O que foi implementado |
|---|---|
| `Q-PAG-1` — a mensagem de teste pesa no veredito? | **não pesa** (alternativa a): os degraus três e quatro ficam fora do catálogo, e a falha deles é dita junto do veredito |
| `Q-PAG-2` — a página entra no Guia do GPS? | **não** (alternativa a) |
| `Q-PAG-3` — ambiente comprometido vira pendência em Minhas atividades? | **não** (alternativa a) |
| `Q-PAG-4` — o relatório nomeia quem o gerou? | sem objeto: o relatório foi cortado |
| Os números de "Limites desta spec" | 5 minutos entre pedidos; 3 mensagens por hora; 7 dias de validade; 10 segundos por resposta do servidor de correio; 20 fatos em 90 dias; retenção de 90 dias — em `diagnostico/domain/limites.py` |

**Confirmado em 24/12/2026** tudo o que está acima. Seguem sem resposta:

| O quê | Estado |
|---|---|
| O sétimo critério de GO-LIVE — quem responde por cada evidência | sem resposta; o manual e o checklist o pedem em branco |
| A dependência das capacidades (T098 da `222`) | segue a proposta da `222` |

## 7. O que não pôde ser verificado fora de um servidor

- **O roteiro C** (T099, `SC-6200`, a parte de pessoa do `SC-6208`): em homologação, com quem exerce
  o papel. Não fecha com o merge.
- **O roteiro D** (T100, `FR-12601`): a autorização expressa da ampliação do papel, antes do deploy
  de cada ambiente. **A ampliação foi autorizada pelo usuário em 25/12/2026**: o papel Administrador
  institucional passa a ter `ambiente:diagnosticar`. O que continua por fazer é do deploy de cada
  ambiente — listar quem tem o papel ali e anotar os nomes, com esta data, no registro de
  implantação (passos 1 e 3 do roteiro).
- **Um servidor de correio de verdade.** Todo envio destes testes foi a um servidor de mentira em
  `127.0.0.1`. A classificação das recusas foi conferida contra as respostas que ele dá; a de um
  servidor institucional, com STARTTLS e conta, só o roteiro C mostra.
- **A entrada institucional de verdade.** A pessoa dos testes e da demonstração entrou pelo provedor
  simulado e pelo de homologação. O e-mail que o diretório do Ifes entrega no registro da pessoa —
  que é o destinatário do teste — só se vê no servidor.
- **A verificação completa dentro do pedido, com os processos da aplicação de produção.** Os 30
  segundos de teto foram exercitados com a execução de verdade, que aqui levou cerca de um segundo;
  o comportamento atrás do proxy, com o tempo-limite de 130 segundos do manual, não.
- **Nada foi comprovado na infraestrutura real do Ifes.**

## 8. A nota das Novidades, em rascunho

Não entrou em `novidades.toml`: a curadoria só admite nota depois de todo PR que ela cita estar na
`main`. Quando o PR existir, a nota é esta, dirigida a quem tem a permissão:

```toml
[[nota]]
id = "diagnostico-do-ambiente-na-tela"
data = AAAA-MM-DD            # o dia em que o PR entrar na main
categoria = "novidade"
relevancia = "relevante"
titulo = "Veja se o sistema está pronto, sem abrir o terminal"
resumo = """
Uma página mostra o que o sistema consegue fazer agora e o que precisa de atenção, com o que fazer
em cada caso. Você também testa o correio com uma mensagem para a sua própria caixa.
"""
exemplo = """
Antes de abrir as inscrições, você abre Diagnóstico do ambiente, pede "Verificar tudo agora" e
envia a mensagem de teste. Em um minuto sabe se os candidatos vão receber o código de acesso.
"""
destino = "interface:diagnostico-do-ambiente"
para_capacidade = "ambiente:diagnosticar"
prs = []                     # o PR desta entrega
specs = ["224"]
```

## 9. Depois do corte do relatório

Saíram a rota, o botão, a composição, a emissão, o rótulo na trilha, dois arquivos de teste e o
exemplar do lote de PDF/A, que voltou a dezesseis. Saiu também o nível de evidência na leitura da
página: só o relatório o mostrava. O banco não mudou. As capturas foram refeitas, sem o botão.

| O quê | Resultado |
|---|---|
| `ruff check .` e `ruff format --check .` | sem erro |
| A suíte inteira contra PostgreSQL, nas fatias do CI | `9654 passed, 14 skipped in 730.38s`; `9758 passed, 12 skipped, 1 xfailed in 696.44s`; `9596 passed, 11 skipped in 684.12s` — 29008 ao todo, sem falha |
