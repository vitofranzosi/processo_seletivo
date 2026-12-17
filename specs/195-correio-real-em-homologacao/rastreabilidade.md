# Rastreabilidade — Envio real de e-mail na homologação

Cada requisito, com o código que o cumpre e o teste que o prende. Os caminhos são relativos a
`backend/`, e `processo_seletivo/` fica implícito no código. Abreviações:

- **mod**: `shared/correio_de_homologacao.py`
- **uni**: `tests/unit/test_correio_de_homologacao.py`
- **desp**: `tests/integration/avisos/test_despacho_falhas.py`
- **prod**: `tests/test_configuracao_producao.py`
- **comp**: `tests/test_compose_do_correio.py`

## Requisitos funcionais

| Requisito | Onde | Teste |
|---|---|---|
| FR-9700 | mod `EmailBackend` | uni `test_o_destinatario_fora_da_lista_fica_so_no_coletor` |
| FR-9701 | mod `send_messages`, `_vai_ao_real` | uni `test_o_destinatario_permitido_recebe_de_verdade_e_o_coletor_guarda_a_copia`, `test_mensagem_com_um_destinatario_fora_da_lista_nao_vai_ao_real`, `test_o_real_e_o_smtp_do_django_com_os_email_da_producao` |
| FR-9702 | mod `permitido` | uni `test_quem_a_lista_permite` |
| FR-9703 | mod `_vai_ao_real` | uni `test_com_a_lista_vazia_nada_sai_do_coletor` |
| FR-9710 | mod `send_messages` | uni `test_a_recusa_do_servidor_real_chega_intacta_a_quem_envia`, `test_zero_do_servidor_real_e_zero_para_quem_envia`, `test_varias_mensagens_numa_conexao_contam_cada_destino` |
| FR-9711 | mod `_copiar_ao_coletor` | uni `test_a_falha_da_copia_nao_muda_o_resultado_do_envio_real` |
| FR-9712 | mod `send_messages` | uni `test_a_falha_do_coletor_para_destinatario_fora_da_lista_sobe` |
| FR-9720 | mod `open` | uni `test_o_real_que_nao_abre_sobe_na_abertura_e_fecha_o_coletor`; desp `test_no_correio_de_homologacao_o_real_que_nao_abre_tambem_nao_registra_tentativa` |
| FR-9721 | mod `open` | uni `test_com_lista_a_conexao_aberta_usa_uma_sessao_so_com_o_servidor_real` |
| FR-9722 | mod `open` | uni `test_sem_lista_abrir_a_conexao_nao_toca_o_servidor_real` |
| FR-9723 | mod `__init__` | uni `test_o_coletor_recebe_o_endereco_do_compose_sem_conta_nem_cifra` |
| FR-9730 | `config/settings/base.py` | uni `test_porta_do_coletor_vazia_vale_o_padrao`, `test_porta_do_coletor_invalida_nomeia_a_variavel` |
| FR-9731 | `config/settings/base.py`; mod `__init__` | uni `test_lista_sem_servidor_real_e_recusada_na_subida`, `test_o_correio_de_homologacao_sem_coletor_e_recusado_na_subida`, `test_a_lista_vazia_dispensa_o_servidor_real`, `test_com_outro_backend_as_variaveis_do_correio_de_homologacao_nao_pesam`, `test_sem_coletor_o_backend_recusa_subir`, `test_lista_sem_servidor_real_e_recusada` |
| FR-9732 | `compose.yaml` (raiz) | comp `test_o_compose_usa_o_correio_de_homologacao_com_o_coletor_do_compose`, `test_o_compose_nao_sobrescreve_o_servidor_real_do_env` |
| FR-9733 | `config/settings/production.py` | prod `test_configuracao_insegura_impede_a_inicializacao` (o caso do correio de homologação) |
| FR-9740 | `.env.example` | comp `test_o_env_de_exemplo_traz_a_lista_vazia` |
| FR-9741 | `specs/195-correio-real-em-homologacao/quickstart.md`; `doc/estudo-envio-real-de-email-2026-12-17.md` §5 | revisão |

## Critérios de sucesso

| Critério | Como se verifica |
|---|---|
| SC-3500 | prova manual de 17/12 no compose local contra o SMTP institucional (T040); validado na homologação em 17/12 (T041) |
| SC-3501 | desp `test_no_correio_de_homologacao_o_real_que_nao_abre_tambem_nao_registra_tentativa` |
| SC-3502 | uni `test_com_lista_a_conexao_aberta_usa_uma_sessao_so_com_o_servidor_real` |
| SC-3503 | uni `test_com_a_lista_vazia_nada_sai_do_coletor`, `test_sem_lista_abrir_a_conexao_nao_toca_o_servidor_real`; a suíte troca o mecanismo pelo de memória |
| SC-3504 | prod `test_configuracao_insegura_impede_a_inicializacao`; uni `test_lista_sem_servidor_real_e_recusada_na_subida`, `test_o_correio_de_homologacao_sem_coletor_e_recusado_na_subida` |
