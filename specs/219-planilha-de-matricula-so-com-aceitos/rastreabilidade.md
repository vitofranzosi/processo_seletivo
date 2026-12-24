# Rastreabilidade: A planilha de matrícula só com quem foi aceito

Os testes partem de `backend/tests/`: `aceitos` é `integration/matriculas/test_so_os_aceitos.py`; `tela` é
`interface/test_exportacao_de_matriculas.py`; `recusas` é `integration/matriculas/test_recusas.py`.

| Requisito | Tarefa | Prova |
|---|---|---|
| FR-12260 | T010, T011, T013 | `aceitos`: só a aceita vai; sai dos dois quem deixa de ser apta; a regularizada; as duas listas |
| FR-12261 | T010, T013 | `aceitos`: a aberta sem requerimento não impede |
| FR-12262 | T010 | `aceitos`: a aceita sem requerimento impede; `recusas`: quem não declarou é nomeado |
| FR-12263 | T012, T013, T016 | `aceitos`: as três razões, e nada de quem saiu; `tela`: a prévia diz quem não vai |
| FR-12264 | T016 | `tela`: a prévia não pede confirmação |
| FR-12265 | T012, T014 | `aceitos`: sem nenhum aceito, a recusa diz quem falta decidir |
| FR-12266 | T012, T015 | `aceitos`: o registro conta e não diz quem; o rótulo longo perde o nome, e não a contagem |
| FR-12267 | T013 | `integration/convocacao/test_desistencia_apos_aceite.py` e `integration/matriculas/test_populacao.py`: o resultado definitivo |
| FR-12268 | T020 | `aceitos`: a hora no nome e o dia no rótulo, às 22:30 |
| FR-12269 | T021 | `tela`: por onde saem os documentos, sem atalho |
| SC-5940 | T010, T033 | `aceitos`: só a aceita vai, na planilha aberta |
| SC-5941 | T011 | `aceitos`: os casos de quem deixa de ser apta, a renúncia sem efeito, a regularizada e as duas listas |
| SC-5942 | T020 | `aceitos`: a hora no nome |
| SC-5943 | T012 | `aceitos`: o registro conta e não diz quem |
| SC-5944 | T010 | `aceitos`: a aberta não impede, a aceita impede |
| UX-3740 | T016 | `tela`: a prévia diz quem não vai |
| UX-3741 | T016 | `tela`: a mesma; `aceitos`: a decidida entra no arquivo seguinte com as de antes |
| UX-3742 | T016 | `tela`: os protocolos juntos, por razão |
