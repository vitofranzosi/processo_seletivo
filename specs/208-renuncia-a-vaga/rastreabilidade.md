# Rastreabilidade: Renúncia à vaga pela área do candidato

Requisito → desenho → tarefa → prova.

- `ALC` = `integration/convocacao/test_alcance_da_desistencia.py`; `ACE` = `integration/convocacao/test_desistencia_apos_aceite.py`
- `REN` = `integration/convocacao/test_renuncia.py`; `REG` = `integration/convocacao/test_registro_da_renuncia.py`
- `EXC` = `integration/convocacao/test_renuncia_sem_efeito.py`; `POR` = `integration/portal/test_renuncia_no_portal.py`
- `CMP` = `unit/inscricoes/test_comprovante_da_renuncia.py`; `MSG` = `integration/inscricoes/test_mensagens_da_renuncia.py`
- `LIB` = `integration/convocacao/test_liberacao_da_renuncia.py`
- `NAV` = `navegador/test_jornada_da_renuncia.py`

Os caminhos são de `backend/tests/`. "comandos", "telas" e "mensagens" são os [contratos](contracts/); `D-` é do [research](research.md).

| Requisito | Desenho | Tarefa | Prova prevista |
|---|---|---|---|
| FR-11200 | D-002, D-006 | T002, T006 | ALC |
| FR-11201 | D-003, D-004 | T003, T004, T007 | ALC, unidade da conta |
| FR-11202 | D-003 | T003 | ALC |
| FR-11203 | D-007 | T008 | ALC |
| FR-11204 | D-007 | T008 | ALC |
| FR-11205 | comandos | T010 | ALC |
| FR-11206 | D-002 | T006 | ALC |
| FR-11207 | D-005 | T002, T010, T012 | ALC, teste do inventário |
| FR-11208 | D-006 | T005, T009 | ALC, `test_obsolescencia.py` |
| FR-11209 | telas, 5 | T011 | ALC |
| FR-11210 | comandos, `admissao` | T023 | unidade da admissão, POR |
| FR-11211 | comandos, `admissao` | T023 | unidade da admissão, POR |
| FR-11212 | D-014 | T015, T045 | ACE, POR |
| FR-11213 | telas, 1 | T045 | POR, vocabulário dos documentos |
| FR-11214 | D-019 | T023 | unidade da admissão, REN |
| FR-11215 | telas, rotas | T029 | POR, inventário de negativas |
| FR-11216 | comandos, `admissao` | T029 | unidade da admissão |
| FR-11220 | telas, 2 | T029 | POR |
| FR-11221 | telas, 2 | T029, T046 | POR |
| FR-11222 | D-010 | T020, T024 | REN |
| FR-11223 | telas, 3 | T024 | REN, POR |
| FR-11224 | D-010 | T019 | suíte da `190` sem mudança |
| FR-11225 | D-018 | T029 | POR |
| FR-11226 | D-011 | T024, T025 | REN |
| FR-11227 | D-013 | T024, T025 | REN |
| FR-11228 | telas, 3 | T024, T029 | POR |
| FR-11230 | D-012; data-model | T021, T022, T024 | REN, append-only |
| FR-11231 | telas, 4 | T029 | POR |
| FR-11232 | D-001 | T032 | REN |
| FR-11233 | D-020 | T026 | REN, pendências da `134` |
| FR-11234 | D-008, D-009 | T033 | REG |
| FR-11235 | telas, 4 | T030, T037, T040 | POR |
| FR-11236 | D-015 | T036, T047 | REG |
| FR-11240 | mensagens e comprovante | T027 | CMP |
| FR-11241 | D-017 | T027 | CMP |
| FR-11242 | mensagens e comprovante | T028 | MSG |
| FR-11243 | mensagens e comprovante | T040 | MSG |
| FR-11244 | D-016 | T028, T040 | MSG |
| FR-11245 | mensagens e comprovante | T042 | `test_situacoes_de_mensagem.py` |
| FR-11250 | telas, 5 | T034 | REG |
| FR-11251 | comandos, `registrar_renuncia` | T032, T034 | REG |
| FR-11252 | D-001 | T032 | REG |
| FR-11253 | telas, 6 | T035 | REG, matriz de cobertura |
| FR-11254 | telas, 6 | T035 | REG |
| FR-11255 | comandos, `tornar_sem_efeito` | T038, T039 | EXC |
| FR-11256 | comandos, `tornar_sem_efeito` | T038, T039 | EXC |
| FR-11257 | D-021 | T038, T039 | EXC |
| FR-11258 | comandos, `registrar_renuncia` | T032 | REG |
| FR-11260 | D-018; telas, 5 | T017 | ACE |
| FR-11261 | telas, 5 | T016, T017 | ACE |
| FR-11262 | D-014 | T015, T016 | ACE |
| FR-11263 | D-014 | T018 | ACE |
| FR-11264 | comandos | T016 | ACE |
| FR-11270 | comandos, trilha | T024, T032, T037, T038 | REN, REG, EXC |
| FR-11271 | telas, 5 | T034 | REG |
| FR-11272 | comandos | T017, T039 | ACE, EXC, autorização |
| FR-11273 | data-model | T037 | REG |
| FR-11280 | D-022 | T052 | `test_configuracao_producao.py`, LIB |
| FR-11281 | D-022 | T052 | `test_configuracao_producao.py` |
| FR-11282 | D-022 | T052 | LIB |
| FR-11283 | D-022 | T052 | LIB |
| UX-2900 | telas, 1; D-024 | T029, T055 | POR, NAV |
| UX-2901 | telas, 2 e 3 | T029 | POR |
| UX-2902 | telas, 2 e 3 | T029 | POR |
| UX-2903 | telas | T029, T043 | NAV |
| UX-2904 | telas, 5 | T034 | REG |
| UX-2905 | wireframes; desde 23/12, o comparativo | T029, T055 a T057 | leitura na revisão |
| UX-2906 | telas, 1; D-024 | T055 | POR, NAV |
| UX-2907 | telas, 4; D-025 | T057 | POR, NAV |
| UX-2908 | telas, 4; D-025 | T057 | POR |
| UX-2909 | telas, 4; mensagens | T058 | POR |
| UX-2910 | telas, 3 e 4 | T056, T057 | POR |
| SC-5000 | D-003 | T013 | ALC |
| SC-5001 | D-007 | T013 | ALC |
| SC-5002 | D-013 | T025 | REN |
| SC-5003 | comandos | T037 | REG |
| SC-5004 | data-model | T037 | REG |
| SC-5005 | D-010 | T019 | suíte da `190` |
| SC-5006 | quickstart | T050 | com pessoas |
| SC-5007 | telas | T043, T049 | NAV e leitor de tela, com pessoa |
| SC-5008 | D-003 | T003, T013 | ALC |
| SC-5009 | D-017 | T027 | CMP |
| SC-5010 | D-022 | T052 | LIB, `test_configuracao_producao.py` |

## A ligação com a spec 156

| Na `156` | Aqui | O que aconteceu |
|---|---|---|
| FR-6418 | FR-11210, FR-11211, FR-11225 | substituído: a oferta chega ao aceite; segue sem motivo |
| FR-6419 | FR-11222 a FR-11227 | substituído: a confirmação é a da `190` |
| FR-6420 | FR-11230, FR-11232 | mantido na essência: nada muda na vaga antes da comissão |
| FR-6421 | FR-11231, FR-11255 | **revogado**: a pessoa não cancela; a comissão pode tornar sem efeito |
| FR-6422 | FR-11240, FR-11242 | substituído: ganha comprovante; o recibo de cancelamento deixa de existir |
| FR-6423 | FR-11250, FR-11251 | mantido, com a palavra nova |
| FR-6424 | FR-11234 | substituído: outro desfecho passa a ser recusado |
| FR-6425 | FR-11235 | substituído |
| FR-6426, FR-6427 | FR-11210, FR-11228 | substituídos |
| FR-6443 | FR-11254 | mantido |
| FR-6444 | FR-11235, casos-limite | mantido |
| UX-622 | UX-2900, UX-2901 | substituído |
| SC-2123, SC-2124, SC-2130 | SC-5002, SC-5003, SC-5004 | substituídos |
| 6ª decisão do usuário | Clarifications | **revista** pelo usuário em 22/12/2026 |
| 7ª decisão do usuário | Clarifications, D-020 | **revista** como consequência, a conferir pelo usuário |
| T027 a T041, abertas | T019 a T047 | absorvidas |
