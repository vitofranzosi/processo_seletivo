# Evidências da 183 — importação da configuração por arquivo

Registro do que foi executado em 10/12/2026 na worktree `auditoria-importacao-processos-4ba26c`,
branch `claude/183-importacao-de-configuracao`. Só entra aqui o que rodou; o que não rodou está na
última seção, com o motivo.

## Testes da feature (PostgreSQL, `DB_NAME=ps_183t`)

| Conjunto | Arquivos | Resultado |
|---|---|---|
| Leitura, tradução e recursos (unitários) | `tests/unit/editais/importacao/` | todos passam; 2 pulados deliberados — os inválidos da camada de domínio, conferidos contra o banco em `tests/importacao/test_exemplos.py` |
| Comando, conferência, decisões, proveniência, exemplos | `tests/importacao/` | todos passam |
| Fluxo completo: importar → completar marco e convocação → submeter → homologar → publicar | `tests/importacao/test_fluxo_completo.py` | 1 passa |
| Telas, confirmação vinculada, orientação e downloads | `tests/interface/test_importacao.py` | 25 passam |
| Painel "Da importação" | `tests/interface/test_importacao_painel.py` | todos passam |
| Inventário das negativas | `tests/test_gramatica_das_portas.py` | 11 passam |

Os cinco primeiros conjuntos juntos: **168 passando e 2 pulados** (13s), mais o fluxo completo.

## Lint e checagem

- `ruff check .` — sem achado.
- `ruff format --check .` — 2471 arquivos já formatados.
- `manage.py check` — sem achado.

## Suíte inteira

Primeira rodada, `-n 4 --dist worksteal`, sem o grupo `navegador`: **22 360 passando, 32 pulados e
6 falhas**, em 621s. Os 32 pulados são deliberados: as jornadas no navegador, sem o grupo opcional,
os pares do vocabulário, a recusa por vendor, o E2E da Caixa e o lote do veraPDF sob demanda.

As seis falhas, uma a uma:

| Guardião | Causa | Correção |
|---|---|---|
| `test_estaticos` (2 casos) | `100%}` e `}}` na folha da importação, lidos como sintaxe de template | `;` e quebra entre as chaves |
| `test_folha_estatica` | a folha nova não estava no registro de quem a carrega | entrada no registro, com as três telas |
| `test_trilha_legivel` | `IMPORTAR_CONFIGURACAO` e `CONFERIR_IMPORTACAO` sem rótulo na trilha | rótulos em `interface/views.py` |
| `test_acessibilidade` (2 casos) | `pontos-de-partida` e `passos` citadas sem regra na folha da tela | regra em `componentes.css`; a orientação carrega a folha da importação e usa `passos-da-orientacao` |
| `test_seed_demo::test_duas_demonstracoes_convivem_com_codigos_distintos` | `inscricoes_em_curso` — o comando congela a relação de inscritos com as inscrições ainda abertas até o minuto seguinte; depende da hora em que roda | nenhuma: passou no reteste, e a feature não toca o `seed_demo` |

Depois das correções, os guardiões afetados e os testes da feature juntos: 1534 passando, 10
pulados, sem falha.

Segunda rodada, sobre o commit final, nas mesmas condições: **22 367 passando e 32 pulados, sem
falha**, em 644s.

## Navegador

Servidor local na porta 8183, banco `ps_183`, identidades `demo.gestor` e `demo.elaborador` pelo
seletor de demonstração. Capturas em [`evidencias/`](evidencias/).

| Roteiro | O que se viu | Captura |
|---|---|---|
| 1 | O Gestor cria o Processo e o Edital 29/2027; o Elaborador vê "Como começar este Edital" com os três pontos de partida | `01` |
| 1 | O arquivo do Edital 28/2026 pede 33 decisões; os atalhos de hora, reserva e caráter resolvem todas e a tela passa a "Pronto para importar" | `02`, `03` |
| 1 | A importação volta à Identificação com o aviso e o painel aberto: 30 itens a conferir, 27 pendências, 3 não importados, 33 decisões, 8 calculados, 52 origens | `04` |
| 4 | Nas outras etapas o painel aparece recolhido; marcar um item grava "✓ conferido por demo.elaborador", a contagem cai, e o grupo do item volta aberto | `05`, `06` |
| 3 | `evento-invertido.json` é recusado pelo domínio com a referência `ev-02` e "Nada foi gravado" | `08` |
| 5 | A conferência com decisões a 375 px: nenhum elemento passa da largura (`scrollWidth` 375) | `07` |
| 6 | A orientação a 375 px, sem transbordo; o zip da *skill* baixa como `application/zip` (43 404 bytes), com o nome no `Content-Disposition` | `09` |

O console não registrou violação de CSP. O único erro foi um 500 das 11:57, de antes da correção do
`{% load estaticos %}` em `importar.html`; a mesma rota respondeu normalmente depois.

Dois defeitos encontrados no navegador e corrigidos na hora: o valor longo da ficha do arquivo caía
para baixo do rótulo (o `dd` ganhou `flex:1 1 16rem`), e marcar um item fechava o grupo dele (a
volta agora leva `grupo=` e o grupo reabre).

O segundo clique no mesmo vínculo de confirmação respondia "o rascunho mudou". O teste de interface
pegou isso, e agora a revisão é conferida pelo comando depois da reserva da chave, como no
reaproveitamento: o segundo clique termina onde o primeiro terminou.

## O que não foi validado

- **SC-2968 — sessão cronometrada com a equipe.** Não houve sessão com pessoas da equipe nesta
  entrega. O roteiro reproduzível é o Roteiro 7 do [quickstart](quickstart.md). Os números da prova
  de conceito são de interações do agente, e não medem tempo humano.
- **SC-2967 — pessoa não técnica obtém o arquivo pela orientação.** A página e o pacote foram
  conferidos pelo agente; ninguém da equipe seguiu a orientação ainda.
- **A *skill* oficial contra um modelo de linguagem real.** O pacote foi conferido por teste
  (conteúdo, esquema idêntico ao do GPS, determinismo); a extração com o núcleo final não foi
  rodada de novo depois da prova de conceito.
- **Os achados A-1 a A-6** (`doc/achados-importacao-estruturada-2026-12-10.md`) continuam
  registrados, sem implementação — são decisão do responsável pelo produto.

## Correções da revisão do PR

Dois achados importantes da revisão de código, corrigidos com teste que falha sem a correção:

- **A retirada da numeração digitada apagava número solto.** A regra própria da tradução tirava
  "10 " de "10 vagas são reservadas…" e transformava "2027" em "27". Agora a tradução retira só o
  que o domínio reconhece como numeração digitada (`numero_de_subitem`, o mesmo do Impede
  `typed_numbering_conflict`). Teste: `test_secoes_so_retiram_a_numeracao_que_o_dominio_recusa`.
- **A omissão de um Evento se desfazia sozinha.** O Evento que a pessoa decidia não importar sumia
  do formulário de decisões, e o envio seguinte não levava a omissão. Agora ele fica, com a caixa
  marcada. Teste: `test_a_omissao_do_evento_sobrevive_a_outra_decisao`.

Depois delas: os testes da feature, de `tests/unit/editais` e de `tests/integration/editais`, e os
guardiões de citação, acessibilidade, estáticos e portas, juntos, deram 2904 passando e 2 pulados
(26s).

Os sete achados menores da mesma revisão, também corrigidos:

| Achado | Correção | Teste |
|---|---|---|
| Confirmação que não confere, sobre rascunho já preenchido, caía na recusa genérica | toda reconferência pergunta antes se o rascunho ainda está vazio, e responde com a tela de conflito | `test_divergencia_sobre_rascunho_ja_preenchido_e_o_conflito` |
| Arquivo grande demais enviado à confirmação dava erro 500 | volta à escolha do arquivo | `test_arquivo_na_confirmacao_volta_a_escolha` |
| Clique duplo em "Marcar como conferido" podia gravar dois eventos | a marca trava a linha do Edital antes de ler as marcas | sem teste próprio: provar a concorrência pede duas conexões simultâneas |
| Código derivado do Perfil podia repetir um código escrito adiante | os códigos escritos são lidos todos antes de derivar | `test_codigo_derivado_nao_repete_codigo_escrito_adiante` |
| Valor provisório do caráter da Etapa com chave errada | uma chave por tipo de pergunta | `test_toda_decisao_obrigatoria_tem_valor_provisorio` |
| Cartão oferecia importar onde a rota dá 404 | o cartão faz a mesma pergunta do porteiro sobre o Processo | `test_processo_encerrado_nao_oferece_importar` |
| «1000» recusado como "fora do formato" | o limite é o da coluna do domínio (999,9999), e a recusa passa a dizê-lo | `test_decimal_acima_do_que_o_gps_guarda_diz_o_limite` |

Os seis testes falham contra o código anterior às correções e passam depois delas. Suíte inteira
depois das nove correções, nas mesmas condições: **22 379 passando e 32 pulados, sem falha**, em
628s.

## A falha do CI no PR (fatia 2/3) e o SC-2963

No CI, `test_um_arquivo_de_um_mib_confere_em_menos_de_cinco_segundos` mediu 6,5s e falhou. A
`main` não tinha andado (`7dafe92f`, a mesma base da branch); a falha era só do teste de tempo.

Medido numa máquina livre, cinco rodadas da conferência de um arquivo de 1 MiB, com 17 seções de
~59 KB:

| Parte | Tempo |
|---|---|
| A importação: ler, traduzir, gravar no *savepoint* e desfazer | 0,050s a 0,059s |
| A mesma conferência com as pendências do GPS, como a tela a faz | 1,915s a 1,967s |

O perfil mostra que quase todo o tempo está na validação de publicação (`publicacoes/`) sobre o
texto das seções, que a composição já roda em qualquer rascunho com esse volume de texto, e não
na importação. **O SC-2963 é atendido no ambiente de desenvolvimento** (1,9s contra 5s). No runner
do CI, dividido entre workers, os mesmos 1,9s viraram 6,5s. O teste automático passou a medir só
a parte da importação, e a medida completa é esta.

**Achado, para registro e não para escopo:** a validação de publicação leva ~1,9s sobre 1 MB de
texto de seções. Nenhum edital medido na prova passa de 106 KB, mas o custo cresce com o texto,
e toda página da composição o paga.

## Divergências entre a spec e o código, corrigidas depois do merge

A revisão da Visão do Sistema de 10/12, conferindo o texto contra a `main` em `01abac3c`, achou três
pontos em que o código fazia menos do que a spec. Os três foram corrigidos a pedido do usuário, com
teste que falha sem a correção:

| Requisito | O que o código fazia | Correção | Teste |
|---|---|---|---|
| FR-8555 — a orientação "na Documentação da gestão" | só o cartão da Identificação e a tela de importar levavam à página | item **Arquivo de configuração** no grupo da ajuda da barra, antes das Novidades — que continuam coladas à Documentação do Sistema (FR-7413) —, para toda identidade | `test_a_orientacao_esta_na_ajuda_da_barra_e_marcada_quando_aberta` |
| FR-8525 — comparar número, ano e título | comparava número e ano | o título entra na comparação, sem diferença de caixa nem de espaço, com aviso próprio | `test_titulo_divergente_avisa_e_caixa_ou_espaco_nao` |
| FR-8550 e a clarificação — outra pessoa registra a própria conferência | um item marcado escondia o botão para todos, e a segunda marca devolvia a primeira | uma marca por pessoa e por item; a primeira continua tirando o item da contagem "a conferir", e quem ainda não conferiu vê **Marcar que também conferi** | `test_outra_pessoa_registra_a_propria_conferencia`, `test_outra_pessoa_ve_a_marca_e_registra_a_propria` |
