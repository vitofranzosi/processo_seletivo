# Rastreabilidade: O instante do sorteio por data e hora

Uma linha para cada identificador que a [spec](spec.md) define. Testes em `backend/tests/`.

| Identificador | Onde mora | Onde se verifica |
|---|---|---|
| FR-10500 | `_marco.html`, `compor_classificacao.html` (`type="datetime-local"`) | `interface/test_instante_do_sorteio_na_composicao.py::test_os_dois_metodos_pedem_data_e_hora_sem_formato`; `verificacao.md`, passo 1 |
| FR-10501 | as duas ajudas `ajuda-quando-*` | o mesmo teste (sem exemplo RFC 3339, sem "Com fuso") |
| FR-10502 | `forms.instante_do_sorteio` | `unit/interface/test_instante_do_sorteio.py` (fuso institucional e horário de verão de 2018); `test_o_metodo_comum_grava_…`, `test_o_metodo_do_marco_grava_…` |
| FR-10503 | `forms.instante_no_campo`, `drawOccurrenceAtNoCampo` | `test_reabrir_e_regravar_sem_tocar_preserva_o_texto`, `test_o_metodo_do_marco_tambem_mostra_e_preserva` |
| FR-10504 | `instante_do_sorteio(…, gravado)` e o oculto `‹prefixo›-occurrenceAtGravado` | `test_o_mesmo_minuto_preserva_o_gravado` (três valores); `test_reabrir_e_regravar_sem_tocar_preserva_o_texto`; `test_mudar_o_minuto_…` |
| FR-10505 | `instante_do_sorteio("") == ""` | `test_o_metodo_que_espera_a_extracao_continua_gravando_vazio`; `unit/editais/test_metodo_sem_a_extracao.py` |
| FR-10506 | `instante_no_campo` devolve vazio para o ilegível | `test_o_ilegivel_volta_com_o_campo_vazio_e_a_recusa_nova`; `test_o_campo_mostra_o_gravado_…` (casos `lixo` e sem fuso) |
| FR-10507 | `views.fragmento_conferir_referencia`; `hx-include` com `-occurrenceEvent` | `test_conferir_considera_o_campo_…`, `…_o_evento_quando_o_campo_esta_vazio`, `…_com_os_dois_vale_o_campo`, `test_o_botao_envia_o_evento_escolhido`; `verificacao.md`, passo 3 |
| FR-10508 | a escolha do Evento continua antes do campo; `disabled` em somente leitura | `test_somente_leitura_mostra_o_gravado_desabilitado`; `interface/test_padroes_da_composicao.py::test_o_instante_escolhido_no_cronograma_e_gravado_e_o_digitado_vale` |
| FR-10509 | `perfis.INSTANTE_AUSENTE`, `INSTANTE_ILEGIVEL`, `INSTANTE_SEM_FUSO` | `unit/editais/test_recusa_do_instante_do_sorteio.py`; `test_gravar_sem_instante_mostra_a_recusa_pelo_rotulo`; `verificacao.md`, passo 5 |
| FR-10510 | `_validar_instante_da_ocorrencia`, inalterada no que aceita | `test_o_que_a_validacao_aceita_nao_muda`; as suítes de `unit/editais`, `integration/editais` e `integration/sorteios` |
| SC-4300 | — | `verificacao.md`, passos 1 e 2 (nenhum caractere de formato digitado) |
| SC-4301 | — | os testes de gravação da US1 e da US2 (nenhuma recusa) |
| SC-4302 | — | `test_reabrir_e_regravar_sem_tocar_preserva_o_texto` (os três valores) |
| SC-4303 | — | os três testes do "Conferir na Caixa"; `verificacao.md`, passo 3 |
| SC-4304 | — | `test_a_recusa_nomeia_o_campo_e_nao_o_identificador_nem_o_formato` |
| SC-4305 | — | indireta: o texto gravado é idêntico ao que se digitaria em RFC 3339 (`test_o_metodo_comum_grava_…`), e o documento publicado e o PDF leem esse texto; nenhuma linha do compositor mudou |
| UX-2200 | regra comum `input[type=datetime-local]` de `gestao/formularios.css` | `verificacao.md`, passos 1 e 6 (1280 px e 375 px) |
| UX-2201 | a primeira opção da escolha do Evento | `verificacao.md`, passo 1 |
| UX-2202 | `aria-describedby` nos dois campos; a recusa no resumo da etapa | `test_o_metodo_comum_ganha_a_ajuda_acessivel`; `interface/test_acessibilidade*.py` |
